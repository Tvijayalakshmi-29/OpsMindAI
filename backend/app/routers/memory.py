"""Hindsight Memory Center endpoints for listing, recalling, and reflecting on memories."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.database import get_db
from app.models.db_models import IncidentRecord
from app.models.schemas import MemoryRecallRequest, MemoryReflectRequest

router = APIRouter(prefix="/api/memory", tags=["memory"])


@router.get("")
async def list_memories(
    request: Request,
    search_query: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    hindsight = request.app.state.hindsight
    items, total, err = await hindsight.list_bank_memories(
        search_query=search_query,
        limit=limit,
    )

    rows = (
        await db.execute(select(IncidentRecord).order_by(desc(IncidentRecord.created_at)).limit(50))
    ).scalars().all()
    relationships = [
        {
            "incident_id": r.id,
            "title": r.title,
            "error_category": r.error_category,
            "service_name": r.service_name,
            "severity": r.severity,
            "solution_worked": r.solution_worked,
            "actual_resolution": r.actual_resolution,
            "hindsight_memory_stored": r.hindsight_memory_stored,
            "hindsight_document_id": r.hindsight_document_id,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]

    return {
        "connected": err is None,
        "bank_id": settings.hindsight_bank_id,
        "items": [item.model_dump() for item in items],
        "total": total,
        "error": err,
        "local_relationships": relationships,
    }


@router.post("/recall")
async def recall_memories(
    body: MemoryRecallRequest,
    request: Request,
) -> dict:
    hindsight = request.app.state.hindsight
    items, err = await hindsight.recall_similar(
        body.query,
        budget=body.budget,
        types=body.types,
    )
    return {
        "connected": err is None,
        "results": [item.model_dump() for item in items],
        "error": err,
    }


@router.post("/reflect")
async def reflect_memories(
    body: MemoryReflectRequest,
    request: Request,
) -> dict:
    hindsight = request.app.state.hindsight
    answer, err = await hindsight.reflect_lessons(
        body.query,
        budget=body.budget,
        context=body.context,
    )
    return {
        "connected": err is None,
        "answer": answer or "",
        "error": err,
    }
