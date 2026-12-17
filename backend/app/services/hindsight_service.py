"""Official Hindsight persistent memory integration via hindsight-client."""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from hindsight_client import Hindsight

from app.config import Settings
from app.models.schemas import RecalledMemoryItem
from app.services.sanitizer import sanitize_logs

logger = logging.getLogger("opsmind.hindsight")


class HindsightUnavailableError(Exception):
    """Raised when Hindsight is unconfigured, unreachable, or returns an error."""


@dataclass
class HindsightOperationResult:
    success: bool
    error: Optional[str] = None
    document_id: Optional[str] = None


class HindsightMemoryService:
    """Manages persistent OpsMind incident memory using Hindsight's retain, recall, and reflect APIs."""

    def __init__(self, settings: Settings, client: Optional[Hindsight] = None):
        self.settings = settings
        self._client: Optional[Hindsight] = client
        self._bank_initialized = False

    def _get_client(self) -> Hindsight:
        if self._client is not None:
            return self._client
        if not self.settings.is_hindsight_configured():
            raise HindsightUnavailableError(
                "Hindsight is not configured. Set HINDSIGHT_API_URL and HINDSIGHT_API_KEY in .env."
            )
        api_key = self.settings.hindsight_api_key.strip() or None
        self._client = Hindsight(
            base_url=self.settings.hindsight_api_url.strip(),
            api_key=api_key,
            timeout=self.settings.hindsight_timeout_seconds,
            max_attempts=2,
        )
        return self._client

    async def close(self) -> None:
        if self._client is not None:
            try:
                await self._client.aclose()
            except Exception as exc:
                logger.warning("Error closing Hindsight client: %s", exc)
            finally:
                self._client = None
                self._bank_initialized = False

    async def ensure_bank(self) -> None:
        """Ensure the OpsMind incident memory bank exists with factual diagnostic disposition."""
        if self._bank_initialized:
            return
        client = self._get_client()
        await asyncio.wait_for(
            client.acreate_bank(
                bank_id=self.settings.hindsight_bank_id,
                name="OpsMind Incident Response Memory",
                mission=(
                    "Store production incident logs, root causes, service metadata, recommended vs. actual "
                    "resolutions, and verified engineer outcomes so DevOps triage improves over time."
                ),
                disposition_skepticism=4,
                disposition_literalism=4,
                disposition_empathy=2,
                enable_observations=True,
            ),
            timeout=self.settings.hindsight_timeout_seconds,
        )
        self._bank_initialized = True

    async def check_connection(self) -> tuple[bool, Optional[str]]:
        """Verify live connectivity to the Hindsight server."""
        if self._client is None and not self.settings.is_hindsight_configured():
            return False, "HINDSIGHT_API_KEY / HINDSIGHT_API_URL not configured in .env."
        try:
            client = self._get_client()
            await asyncio.wait_for(client.aget_version(), timeout=min(10.0, self.settings.hindsight_timeout_seconds))
            await self.ensure_bank()
            return True, None
        except Exception as exc:
            logger.warning("Hindsight health check failed: %s", exc)
            return False, f"Hindsight connection failed: {exc}"

    async def retain_incident(
        self,
        *,
        incident_id: str,
        title: str,
        service_name: str,
        deployment_version: str,
        error_category: str,
        severity: str,
        root_cause: str,
        recommended_resolution: str,
        actual_resolution: Optional[str],
        solution_worked: Optional[bool],
        engineer_feedback: Optional[str],
        log_excerpt: str,
        timestamp: Optional[datetime] = None,
        is_synthetic_demo: bool = False,
    ) -> HindsightOperationResult:
        """Persist a sanitized incident and resolution record into Hindsight."""
        try:
            await self.ensure_bank()
            client = self._get_client()
        except Exception as exc:
            msg = f"Hindsight unavailable during retain: {exc}"
            logger.error(msg)
            return HindsightOperationResult(success=False, error=msg)

        sanitized_excerpt = sanitize_logs(log_excerpt).sanitized_text[:1800]
        outcome_label = (
            "SUCCEEDED"
            if solution_worked is True
            else "FAILED"
            if solution_worked is False
            else "PENDING_FEEDBACK"
        )
        ts = timestamp or datetime.now(timezone.utc)
        doc_id = f"incident-{incident_id}"

        content = (
            f"Incident ID: {incident_id}\n"
            f"Title: {title}\n"
            f"Service: {service_name} | Deployment: {deployment_version}\n"
            f"Error Category: {error_category} | Severity: {severity.upper()}\n"
            f"Demo Synthetic Flag: {str(is_synthetic_demo).lower()}\n"
            f"Root Cause: {root_cause}\n"
            f"Recommended Resolution: {recommended_resolution}\n"
            f"Actual Resolution Applied: {actual_resolution or 'Not yet confirmed by engineer'}\n"
            f"Resolution Worked: {outcome_label}\n"
            f"Engineer Feedback: {engineer_feedback or 'None provided yet'}\n"
            f"Timestamp: {ts.isoformat()}\n"
            f"Sanitized Log Excerpt:\n{sanitized_excerpt}"
        )

        metadata: Dict[str, str] = {
            "incident_id": incident_id,
            "service_name": service_name,
            "deployment_version": deployment_version,
            "error_category": error_category,
            "severity": severity,
            "outcome": outcome_label,
            "is_synthetic_demo": str(is_synthetic_demo).lower(),
        }

        tags = [f"service:{service_name}", f"severity:{severity}", f"outcome:{outcome_label.lower()}"]
        if is_synthetic_demo:
            tags.append("synthetic-demo")

        try:
            await asyncio.wait_for(
                client.aretain(
                    bank_id=self.settings.hindsight_bank_id,
                    content=content,
                    context=f"Incident {incident_id} on {service_name} ({error_category}) [{outcome_label}]",
                    timestamp=ts,
                    document_id=doc_id,
                    metadata=metadata,
                    tags=tags,
                    retain_async=False,
                ),
                timeout=self.settings.hindsight_timeout_seconds,
            )
            return HindsightOperationResult(success=True, document_id=doc_id)
        except Exception as exc:
            msg = f"Failed to retain incident {incident_id} in Hindsight: {exc}"
            logger.error(msg)
            return HindsightOperationResult(success=False, error=msg)

    async def recall_similar(
        self,
        query: str,
        *,
        budget: str = "mid",
        types: Optional[List[str]] = None,
        max_tokens: int = 4096,
    ) -> tuple[List[RecalledMemoryItem], Optional[str]]:
        """Retrieve relevant historical incident memories from Hindsight."""
        try:
            await self.ensure_bank()
            client = self._get_client()
            resp = await asyncio.wait_for(
                client.arecall(
                    bank_id=self.settings.hindsight_bank_id,
                    query=query[:1500],
                    types=types or ["world", "experience", "observation"],
                    max_tokens=max_tokens,
                    budget=budget,
                    include_chunks=True,
                ),
                timeout=self.settings.hindsight_timeout_seconds,
            )
        except Exception as exc:
            msg = f"Hindsight recall failed: {exc}"
            logger.warning(msg)
            return [], msg

        chunks = getattr(resp, "chunks", None) or {}
        items: List[RecalledMemoryItem] = []
        for r in getattr(resp, "results", None) or []:
            chunk_text: Optional[str] = None
            chunk_id = getattr(r, "chunk_id", None)
            if chunk_id and chunk_id in chunks:
                chunk_obj = chunks[chunk_id]
                chunk_text = getattr(chunk_obj, "text", None)

            occurred = getattr(r, "occurred_start", None) or getattr(r, "mentioned_at", None)
            items.append(
                RecalledMemoryItem(
                    memory_id=getattr(r, "id", None),
                    text=getattr(r, "text", ""),
                    memory_type=getattr(r, "type", None) or "world",
                    context=getattr(r, "context", None),
                    occurred_at=str(occurred) if occurred else None,
                    source_chunk=chunk_text,
                    metadata=dict(getattr(r, "metadata", None) or {}),
                )
            )
        return items, None

    async def reflect_lessons(
        self,
        query: str,
        *,
        budget: str = "mid",
        context: Optional[str] = None,
    ) -> tuple[Optional[str], Optional[str]]:
        """Synthesize lessons across stored incident memories using Hindsight reflect."""
        try:
            await self.ensure_bank()
            client = self._get_client()
            resp = await asyncio.wait_for(
                client.areflect(
                    bank_id=self.settings.hindsight_bank_id,
                    query=query[:1500],
                    budget=budget,
                    context=context,
                ),
                timeout=self.settings.hindsight_timeout_seconds,
            )
            return getattr(resp, "text", "") or "", None
        except Exception as exc:
            msg = f"Hindsight reflect failed: {exc}"
            logger.warning(msg)
            return None, msg

    async def list_bank_memories(
        self,
        *,
        search_query: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[List[RecalledMemoryItem], int, Optional[str]]:
        """List stored memory units directly from the Hindsight bank."""
        try:
            await self.ensure_bank()
            client = self._get_client()
            resp = await asyncio.wait_for(
                client.alist_memories(
                    bank_id=self.settings.hindsight_bank_id,
                    search_query=search_query or None,
                    limit=limit,
                    offset=offset,
                ),
                timeout=self.settings.hindsight_timeout_seconds,
            )
        except Exception as exc:
            msg = f"Failed to list Hindsight memories: {exc}"
            logger.warning(msg)
            return [], 0, msg

        items: List[RecalledMemoryItem] = []
        for raw in getattr(resp, "items", None) or []:
            if isinstance(raw, dict):
                items.append(
                    RecalledMemoryItem(
                        memory_id=raw.get("id") or raw.get("memory_id"),
                        text=raw.get("text", ""),
                        memory_type=raw.get("type") or raw.get("fact_type") or "world",
                        context=raw.get("context"),
                        occurred_at=str(raw.get("occurred_start") or raw.get("created_at") or "") or None,
                        metadata=raw.get("metadata") or {},
                    )
                )
            else:
                items.append(
                    RecalledMemoryItem(
                        memory_id=getattr(raw, "id", None),
                        text=getattr(raw, "text", str(raw)),
                        memory_type=getattr(raw, "type", None) or "world",
                        context=getattr(raw, "context", None),
                        occurred_at=str(getattr(raw, "occurred_start", None) or "") or None,
                        metadata=dict(getattr(raw, "metadata", None) or {}),
                    )
                )
        total = getattr(resp, "total", len(items))
        return items, int(total), None
