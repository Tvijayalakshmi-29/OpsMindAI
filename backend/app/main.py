"""FastAPI application entrypoint, lifespan management, CORS, and rate limiting."""

import logging
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from typing import Deque, Dict

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import Settings, get_settings
from app.database import init_db
from app.routers import analytics, chat, demo, health, incidents, memory
from app.services.agent_workflow import OpsMindAgentWorkflow
from app.services.groq_client import GroqClientWrapper
from app.services.hindsight_service import HindsightMemoryService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("opsmind.main")


class InMemoryRateLimiter:
    """Simple sliding-window per-client rate limiter."""

    def __init__(self, max_requests_per_minute: int):
        self.max_requests = max(1, max_requests_per_minute)
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    async def check(self, request: Request) -> None:
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        window = self._hits[client_ip]
        while window and now - window[0] > 60.0:
            window.popleft()
        if len(window) >= self.max_requests:
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded ({self.max_requests} requests/minute). Please retry shortly.",
            )
        window.append(now)


def create_app(
    settings_override: Settings | None = None,
    hindsight_override: HindsightMemoryService | None = None,
    groq_override: GroqClientWrapper | None = None,
) -> FastAPI:
    settings = settings_override or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        await init_db()
        logger.info("OpsMind AI started (primary model=%s, bank=%s)", settings.groq_primary_model, settings.hindsight_bank_id)
        try:
            yield
        finally:
            await app.state.hindsight.close()

    app = FastAPI(
        title="OpsMind AI – Self-Learning Incident Response Agent",
        version="1.0.0",
        description="Intelligent DevOps incident response agent powered by Groq and Hindsight persistent memory.",
        lifespan=lifespan,
    )

    hindsight_service = hindsight_override or HindsightMemoryService(settings)
    groq_client = groq_override or GroqClientWrapper(settings)
    app.state.settings = settings
    app.state.hindsight = hindsight_service
    app.state.groq = groq_client
    app.state.agent = OpsMindAgentWorkflow(groq=groq_client, hindsight=hindsight_service)
    app.state.rate_limiter = InMemoryRateLimiter(settings.rate_limit_requests_per_minute)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server exception: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal server error occurred. Check backend logs for details."},
        )

    app.include_router(health.router)
    app.include_router(incidents.router)
    app.include_router(memory.router)
    app.include_router(chat.router)
    app.include_router(analytics.router)
    app.include_router(demo.router)

    if settings.serve_static_frontend:
        from pathlib import Path
        from fastapi.responses import FileResponse
        from fastapi.staticfiles import StaticFiles

        dist_dir = Path(__file__).resolve().parents[2] / "frontend" / "dist"
        if dist_dir.is_dir():
            assets_dir = dist_dir / "assets"
            if assets_dir.is_dir():
                app.mount("/assets", StaticFiles(directory=assets_dir), name="frontend-assets")

            @app.get("/{full_path:path}", include_in_schema=False)
            async def spa_fallback(full_path: str):
                if full_path.startswith("api/"):
                    raise HTTPException(status_code=404, detail="API route not found.")
                candidate = dist_dir / full_path
                if full_path and candidate.is_file():
                    return FileResponse(candidate)
                return FileResponse(dist_dir / "index.html")

    return app


app = create_app()
