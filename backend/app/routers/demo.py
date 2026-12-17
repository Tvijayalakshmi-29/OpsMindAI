"""Demo mode endpoints for guided synthetic incident demonstrations."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.db_models import IncidentRecord
from app.models.schemas import DemoScenarioInfo, IncidentResponse
from app.routers.incidents import create_and_analyze_incident
from app.services.demo_service import get_demo_scenario, get_demo_scenarios

router = APIRouter(prefix="/api/demo", tags=["demo"])


@router.get("/scenarios", response_model=List[DemoScenarioInfo])
async def list_demo_scenarios() -> List[DemoScenarioInfo]:
    return get_demo_scenarios()


@router.post("/run/{scenario_key}", response_model=IncidentResponse)
async def run_demo_scenario(
    scenario_key: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> IncidentResponse:
    await request.app.state.rate_limiter.check(request)
    try:
        scenario = get_demo_scenario(scenario_key)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return await create_and_analyze_incident(
        request=request,
        db=db,
        logs=scenario.logs,
        service_name=scenario.service_name,
        deployment_version=scenario.deployment_version,
        title=scenario.title,
        is_synthetic_demo=True,
    )


@router.delete("/reset")
async def reset_demo_incidents(db: AsyncSession = Depends(get_db)) -> dict:
    result = await db.execute(
        delete(IncidentRecord).where(IncidentRecord.is_synthetic_demo.is_(True))
    )
    await db.commit()
    deleted = result.rowcount or 0
    return {
        "deleted_count": deleted,
        "message": f"Removed {deleted} synthetic demo incident record(s) from local metadata.",
    }
