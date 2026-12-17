"""Pytest fixtures and documented test doubles for OpsMind AI."""

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import Settings
from app.database import Base, get_db
from app.main import create_app
from app.services.hindsight_service import HindsightMemoryService


class FakeHindsightSDKClient:
    """In-memory test double mimicking hindsight_client.Hindsight async methods."""

    def __init__(self, fail_on: Optional[str] = None):
        self.fail_on = fail_on
        self.banks: Dict[str, Dict[str, Any]] = {}
        self.retained: List[Dict[str, Any]] = []

    async def aget_version(self) -> SimpleNamespace:
        if self.fail_on == "version":
            raise ConnectionError("Hindsight server unreachable")
        return SimpleNamespace(api_version="1.3.2")

    async def acreate_bank(self, bank_id: str, **kwargs: Any) -> SimpleNamespace:
        if self.fail_on == "create_bank":
            raise ConnectionError("Bank creation failed")
        self.banks[bank_id] = kwargs
        return SimpleNamespace(bank_id=bank_id)

    async def aretain(self, bank_id: str, content: str, **kwargs: Any) -> SimpleNamespace:
        if self.fail_on == "retain":
            raise TimeoutError("Hindsight retain timed out")
        doc_id = kwargs.get("document_id") or f"doc-{len(self.retained) + 1}"
        # Replace if same document_id (like feedback update)
        self.retained = [r for r in self.retained if r["document_id"] != doc_id]
        self.retained.append(
            {
                "id": f"mem-{len(self.retained) + 1}",
                "bank_id": bank_id,
                "content": content,
                "document_id": doc_id,
                "context": kwargs.get("context"),
                "metadata": kwargs.get("metadata") or {},
                "occurred_start": str(kwargs.get("timestamp") or ""),
            }
        )
        return SimpleNamespace(success=True, document_id=doc_id)

    async def arecall(self, bank_id: str, query: str, **kwargs: Any) -> SimpleNamespace:
        if self.fail_on == "recall":
            raise ConnectionError("Hindsight recall connection refused")
        q_tokens = {w.lower() for w in query.split() if len(w) > 3}
        matched = []
        for item in self.retained:
            text_lower = item["content"].lower()
            if any(tok in text_lower for tok in q_tokens) or not q_tokens:
                matched.append(
                    SimpleNamespace(
                        id=item["id"],
                        text=item["content"],
                        type="experience",
                        context=item["context"],
                        occurred_start=item["occurred_start"],
                        mentioned_at=None,
                        chunk_id=None,
                        metadata=item["metadata"],
                    )
                )
        return SimpleNamespace(results=matched, chunks={})

    async def areflect(self, bank_id: str, query: str, **kwargs: Any) -> SimpleNamespace:
        if self.fail_on == "reflect":
            raise ConnectionError("Hindsight reflect unavailable")
        if not self.retained:
            return SimpleNamespace(text="No incidents stored yet.")
        summary = " | ".join(r["content"].splitlines()[0] for r in self.retained[:3])
        return SimpleNamespace(text=f"Synthesized lessons across {len(self.retained)} incidents: {summary}")

    async def alist_memories(self, bank_id: str, **kwargs: Any) -> SimpleNamespace:
        if self.fail_on == "list":
            raise ConnectionError("Hindsight list unavailable")
        items = [
            SimpleNamespace(
                id=r["id"],
                text=r["content"],
                type="experience",
                context=r["context"],
                occurred_start=r["occurred_start"],
                metadata=r["metadata"],
            )
            for r in self.retained
        ]
        return SimpleNamespace(items=items, total=len(items))

    async def aclose(self) -> None:
        return None


class FakeGroqClient:
    """Deterministic async Groq test double supporting tool calls, fallback, and error simulation."""

    def __init__(self, settings: Settings, mode: str = "normal"):
        self.settings = settings
        self.mode = mode
        self.calls: List[Dict[str, Any]] = []

    async def chat_completion(self, messages, tools=None, tool_choice=None, **kwargs):
        self.calls.append({"messages": messages, "tools": tools})
        if self.mode == "rate_limit":
            from app.services.groq_client import GroqServiceError

            raise GroqServiceError("Rate limit exceeded", status_code=429)

        if tools:
            # First turn: request recall_similar_incidents tool call, second turn: finish
            has_tool_result = any(m.get("role") == "tool" for m in messages)
            if not has_tool_result:
                if self.mode == "malformed_tool_args":
                    tc = SimpleNamespace(
                        id="call_bad_json",
                        function=SimpleNamespace(name="recall_similar_incidents", arguments="{bad json"),
                    )
                    return (
                        SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="", tool_calls=[tc]))]),
                        self.settings.groq_primary_model,
                    )
                if self.mode == "missing_tool_args":
                    tc = SimpleNamespace(
                        id="call_missing",
                        function=SimpleNamespace(name="recall_similar_incidents", arguments="{}"),
                    )
                    return (
                        SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="", tool_calls=[tc]))]),
                        self.settings.groq_primary_model,
                    )
                tc = SimpleNamespace(
                    id="call_1",
                    function=SimpleNamespace(
                        name="recall_similar_incidents",
                        arguments='{"incident_summary": "HikariPool timeout", "service_name": "checkout-service"}',
                    ),
                )
                return (
                    SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="", tool_calls=[tc]))]),
                    self.settings.groq_primary_model,
                )
            return (
                SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="Done", tool_calls=None))]),
                self.settings.groq_primary_model,
            )

        if self.mode == "malformed_json":
            return (
                SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="NOT JSON AT ALL"))]),
                self.settings.groq_fallback_model,
            )

        user_msg = messages[-1]["content"]
        if "Engineer Question:" in user_msg:
            return (
                SimpleNamespace(
                    choices=[
                        SimpleNamespace(
                            message=SimpleNamespace(
                                content="Based on Hindsight memory, previous HikariCP timeouts were fixed by increasing maximumPoolSize."
                            )
                        )
                    ]
                ),
                self.settings.groq_primary_model,
            )

        has_memory = "NONE (Stateless" not in user_msg and "No similar historical incidents found" not in user_msg
        payload = {
            "title": "PostgreSQL HikariPool Exhaustion" if "HikariPool" in user_msg else "Database Incident",
            "error_category": "Database Connection Pool Exhaustion",
            "severity": "critical",
            "ai_diagnosis": (
                "Context-aware diagnosis referencing prior Hindsight incident."
                if has_memory
                else "Generic connection timeout diagnosis from current logs."
            ),
            "root_cause": (
                "Connection pool exhaustion matching prior checkout-service regression."
                if has_memory
                else "Possible database connection exhaustion or network latency."
            ),
            "confidence_score": 91 if has_memory else 68,
            "confidence_explanation": (
                "High confidence: corroborated by confirmed Hindsight incident memory."
                if has_memory
                else "Moderate confidence: no historical incidents available."
            ),
            "recommended_steps": [
                {
                    "step": "Inspect HikariCP maximumPoolSize and active/idle connection metrics.",
                    "rationale": "Confirmed root cause in prior incidents." if has_memory else "Standard DB check.",
                    "requires_human_approval": True,
                    "command_hint": "curl -s http://localhost:8080/actuator/metrics/hikaricp.connections.active",
                }
            ],
            "historical_facts": ["Prior incident confirmed HikariCP pool exhaustion fix."] if has_memory else [],
            "new_hypotheses": ["Webhook worker or session leak holding connections open."],
        }
        import json

        return (
            SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))]),
            self.settings.groq_primary_model,
        )


@pytest_asyncio.fixture
async def test_db_engine(tmp_path):
    db_file = tmp_path / "test_opsmind.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file.as_posix()}", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def test_app(test_db_engine) -> FastAPI:
    settings = Settings(
        groq_api_key="gsk_test_dummy_key_1234567890",
        hindsight_api_url="http://localhost:8888",
        hindsight_api_key="",
        hindsight_bank_id="opsmind-test",
    )
    fake_sdk = FakeHindsightSDKClient()
    hindsight_service = HindsightMemoryService(settings, client=fake_sdk)  # type: ignore[arg-type]
    fake_groq = FakeGroqClient(settings)

    app = create_app(
        settings_override=settings,
        hindsight_override=hindsight_service,
        groq_override=fake_groq,  # type: ignore[arg-type]
    )

    session_factory = async_sessionmaker(bind=test_db_engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    return app


@pytest_asyncio.fixture
async def async_client(test_app: FastAPI):
    transport = ASGITransport(app=test_app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client
