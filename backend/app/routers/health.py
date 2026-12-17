"""Health check endpoint verifying Database, Groq config, and Hindsight connectivity."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.database import get_db
from app.models.schemas import HealthStatusResponse

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthStatusResponse)
async def health_check(
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> HealthStatusResponse:
    db_ok = False
    try:
        await db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    hindsight_service = request.app.state.hindsight
    hindsight_connected, hindsight_error = await hindsight_service.check_connection()

    groq_ok = settings.is_groq_configured()
    overall = "healthy" if (db_ok and groq_ok and hindsight_connected) else "degraded"

    return HealthStatusResponse(
        status=overall,
        app_name=settings.app_name,
        groq_configured=groq_ok,
        groq_primary_model=settings.groq_primary_model,
        groq_fallback_model=settings.groq_fallback_model,
        hindsight_configured=settings.is_hindsight_configured(),
        hindsight_connected=hindsight_connected,
        hindsight_bank_id=settings.hindsight_bank_id,
        hindsight_api_url=settings.hindsight_api_url,
        hindsight_error=hindsight_error,
        database_connected=db_ok,
    )
