"""Incident analysis, upload, feedback, history, and Before/After comparison endpoints."""

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.database import get_db
from app.models.db_models import IncidentRecord
from app.models.schemas import (
    IncidentAnalyzeRequest,
    IncidentFeedbackRequest,
    IncidentResponse,
    MemoryComparisonRequest,
    MemoryComparisonResponse,
    RecalledMemoryItem,
    RecommendedStep,
)
from app.services.groq_client import GroqServiceError
from app.services.sanitizer import validate_uploaded_log_file

router = APIRouter(prefix="/api/incidents", tags=["incidents"])


def generate_incident_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    suffix = uuid.uuid4().hex[:6].upper()
    return f"INC-{stamp}-{suffix}"


def _safe_json_loads(raw: Optional[str], default: Any) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return default


def record_to_response(
    rec: IncidentRecord,
    *,
    redactions_applied: int = 0,
    tool_trace: Optional[List[Dict[str, Any]]] = None,
) -> IncidentResponse:
    steps_raw = _safe_json_loads(rec.recommended_steps_json, [])
    steps = [RecommendedStep(**s) for s in steps_raw if isinstance(s, dict)]

    similar_raw = _safe_json_loads(rec.similar_incidents_json, [])
    similar = [RecalledMemoryItem(**m) for m in similar_raw if isinstance(m, dict)]

    return IncidentResponse(
        id=rec.id,
        title=rec.title,
        service_name=rec.service_name,
        deployment_version=rec.deployment_version,
        raw_logs_sanitized=rec.raw_logs_sanitized,
        error_category=rec.error_category,
        severity=rec.severity,  # type: ignore[arg-type]
        ai_diagnosis=rec.ai_diagnosis,
        root_cause=rec.root_cause,
        confidence_score=rec.confidence_score,
        confidence_explanation=rec.confidence_explanation,
        recommended_steps=steps,
        similar_incidents=similar,
        historical_facts=_safe_json_loads(rec.historical_facts_json, []),
        new_hypotheses=_safe_json_loads(rec.new_hypotheses_json, []),
        actual_resolution=rec.actual_resolution,
        resolution_status=rec.resolution_status,  # type: ignore[arg-type]
        solution_worked=rec.solution_worked,
        engineer_feedback=rec.engineer_feedback,
        hindsight_memory_stored=rec.hindsight_memory_stored,
        hindsight_document_id=rec.hindsight_document_id,
        hindsight_error=rec.hindsight_error,
        model_used=rec.model_used,
        is_synthetic_demo=rec.is_synthetic_demo,
        resolution_time_minutes=rec.resolution_time_minutes,
        redactions_applied=redactions_applied,
        tool_trace=tool_trace or [],
        created_at=rec.created_at,
        resolved_at=rec.resolved_at,
    )


async def create_and_analyze_incident(
    *,
    request: Request,
    db: AsyncSession,
    logs: str,
    service_name: str,
    deployment_version: str,
    title: Optional[str] = None,
    is_synthetic_demo: bool = False,
) -> IncidentResponse:
    """Shared incident ingestion, analysis, SQLite persistence, and Hindsight retain helper."""
    agent = request.app.state.agent
    hindsight = request.app.state.hindsight

    try:
        outcome = await agent.run_incident_pipeline(
            logs=logs,
            service_name=service_name,
            deployment_version=deployment_version,
            custom_title=title,
        )
    except GroqServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    payload = outcome["payload"]
    incident_id = generate_incident_id()
    recommended_summary = "; ".join(s.step for s in payload.recommended_steps[:3])

    retain_res = await hindsight.retain_incident(
        incident_id=incident_id,
        title=payload.title,
        service_name=service_name,
        deployment_version=deployment_version,
        error_category=payload.error_category,
        severity=payload.severity,
        root_cause=payload.root_cause,
        recommended_resolution=recommended_summary,
        actual_resolution=None,
        solution_worked=None,
        engineer_feedback=None,
        log_excerpt=outcome["sanitized_logs"],
        is_synthetic_demo=is_synthetic_demo,
    )

    combined_hindsight_error = outcome["hindsight_error"]
    if retain_res.error:
        combined_hindsight_error = (
            f"{combined_hindsight_error}; {retain_res.error}"
            if combined_hindsight_error
            else retain_res.error
        )

    rec = IncidentRecord(
        id=incident_id,
        title=payload.title,
        service_name=service_name,
        deployment_version=deployment_version,
        raw_logs_sanitized=outcome["sanitized_logs"],
        error_category=payload.error_category,
        severity=payload.severity,
        ai_diagnosis=payload.ai_diagnosis,
        root_cause=payload.root_cause,
        confidence_score=payload.confidence_score,
        confidence_explanation=payload.confidence_explanation,
        recommended_steps_json=json.dumps([s.model_dump() for s in payload.recommended_steps]),
        similar_incidents_json=json.dumps([m.model_dump() for m in outcome["recalled_memories"]]),
        historical_facts_json=json.dumps(payload.historical_facts),
        new_hypotheses_json=json.dumps(payload.new_hypotheses),
        resolution_status="open",
        hindsight_memory_stored=retain_res.success,
        hindsight_document_id=retain_res.document_id,
        hindsight_error=combined_hindsight_error,
        model_used=outcome["model_used"],
        is_synthetic_demo=is_synthetic_demo,
    )
    db.add(rec)
    await db.commit()
    await db.refresh(rec)

    return record_to_response(
        rec,
        redactions_applied=outcome["redactions_applied"],
        tool_trace=outcome["tool_trace"],
    )


@router.post("/analyze", response_model=IncidentResponse)
async def analyze_incident_endpoint(
    body: IncidentAnalyzeRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> IncidentResponse:
    await request.app.state.rate_limiter.check(request)
    return await create_and_analyze_incident(
        request=request,
        db=db,
        logs=body.logs,
        service_name=body.service_name,
        deployment_version=body.deployment_version,
        title=body.title,
        is_synthetic_demo=body.is_synthetic_demo,
    )


@router.post("/upload", response_model=IncidentResponse)
async def upload_incident_log(
    request: Request,
    file: UploadFile = File(...),
    service_name: str = Form("unknown-service"),
    deployment_version: str = Form("unknown"),
    title: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> IncidentResponse:
    await request.app.state.rate_limiter.check(request)
    content = await file.read()
    try:
        logs = validate_uploaded_log_file(
            file.filename or "",
            content,
            settings.max_upload_bytes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return await create_and_analyze_incident(
        request=request,
        db=db,
        logs=logs,
        service_name=service_name,
        deployment_version=deployment_version,
        title=title,
        is_synthetic_demo=False,
    )


@router.post("/compare-memory", response_model=MemoryComparisonResponse)
async def compare_memory_endpoint(
    body: MemoryComparisonRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> MemoryComparisonResponse:
    await request.app.state.rate_limiter.check(request)
    agent = request.app.state.agent

    result = await db.execute(
        select(IncidentRecord)
        .where(IncidentRecord.actual_resolution.is_not(None))
        .order_by(desc(IncidentRecord.created_at))
        .limit(5)
    )
    local_outcomes = [
        {
            "incident_id": row.id,
            "title": row.title,
            "solution_worked": row.solution_worked,
            "actual_resolution": row.actual_resolution,
        }
        for row in result.scalars().all()
    ]

    try:
        return await agent.compare_before_after_memory(
            logs=body.logs,
            service_name=body.service_name,
            deployment_version=body.deployment_version,
            local_incident_outcomes=local_outcomes,
        )
    except GroqServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("", response_model=List[IncidentResponse])
async def list_incidents(
    search: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    worked: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> List[IncidentResponse]:
    stmt = select(IncidentRecord).order_by(desc(IncidentRecord.created_at))
    if severity:
        stmt = stmt.where(IncidentRecord.severity == severity.lower())
    if status:
        stmt = stmt.where(IncidentRecord.resolution_status == status.lower())
    if worked in {"true", "false"}:
        stmt = stmt.where(IncidentRecord.solution_worked == (worked == "true"))

    rows = (await db.execute(stmt)).scalars().all()
    if search:
        q = search.lower().strip()
        rows = [
            r
            for r in rows
            if q in r.id.lower()
            or q in r.title.lower()
            or q in r.error_category.lower()
            or q in r.root_cause.lower()
            or q in r.service_name.lower()
            or q in r.raw_logs_sanitized.lower()
        ]
    return [record_to_response(r) for r in rows]


@router.get("/{incident_id}", response_model=IncidentResponse)
async def get_incident(incident_id: str, db: AsyncSession = Depends(get_db)) -> IncidentResponse:
    rec = await db.get(IncidentRecord, incident_id)
    if not rec:
        raise HTTPException(status_code=404, detail=f"Incident '{incident_id}' not found.")
    return record_to_response(rec)


@router.post("/{incident_id}/feedback", response_model=IncidentResponse)
async def submit_feedback(
    incident_id: str,
    body: IncidentFeedbackRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> IncidentResponse:
    rec = await db.get(IncidentRecord, incident_id)
    if not rec:
        raise HTTPException(status_code=404, detail=f"Incident '{incident_id}' not found.")

    rec.solution_worked = body.solution_worked
    rec.actual_resolution = body.actual_resolution.strip()
    rec.engineer_feedback = body.engineer_feedback.strip() or None
    rec.resolution_status = "resolved" if body.solution_worked else "failed"
    rec.resolved_at = datetime.now(timezone.utc)
    if body.resolution_time_minutes is not None:
        rec.resolution_time_minutes = body.resolution_time_minutes

    steps_raw = _safe_json_loads(rec.recommended_steps_json, [])
    recommended_summary = "; ".join(
        str(s.get("step", "")) for s in steps_raw[:3] if isinstance(s, dict)
    )

    hindsight = request.app.state.hindsight
    retain_res = await hindsight.retain_incident(
        incident_id=rec.id,
        title=rec.title,
        service_name=rec.service_name,
        deployment_version=rec.deployment_version,
        error_category=rec.error_category,
        severity=rec.severity,
        root_cause=rec.root_cause,
        recommended_resolution=recommended_summary,
        actual_resolution=rec.actual_resolution,
        solution_worked=rec.solution_worked,
        engineer_feedback=rec.engineer_feedback,
        log_excerpt=rec.raw_logs_sanitized,
        timestamp=rec.resolved_at,
        is_synthetic_demo=rec.is_synthetic_demo,
    )

    rec.hindsight_memory_stored = retain_res.success
    if retain_res.document_id:
        rec.hindsight_document_id = retain_res.document_id
    rec.hindsight_error = retain_res.error

    await db.commit()
    await db.refresh(rec)
    return record_to_response(rec)
