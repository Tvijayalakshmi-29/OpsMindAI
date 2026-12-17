"""Analytics and Dashboard telemetry computed exclusively from real SQLite incident records."""

import json
from collections import Counter, defaultdict
from typing import Dict

from fastapi import APIRouter, Depends
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.db_models import IncidentRecord
from app.routers.incidents import record_to_response

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/overview")
async def get_analytics_overview(db: AsyncSession = Depends(get_db)) -> dict:
    rows = (
        await db.execute(select(IncidentRecord).order_by(desc(IncidentRecord.created_at)))
    ).scalars().all()

    total = len(rows)
    active = sum(1 for r in rows if r.resolution_status in {"open", "investigating"})
    resolved = sum(1 for r in rows if r.resolution_status == "resolved")
    failed = sum(1 for r in rows if r.resolution_status == "failed")
    hindsight_synced = sum(1 for r in rows if r.hindsight_memory_stored)

    category_counts = Counter(r.error_category for r in rows)
    recurring = sum(1 for r in rows if category_counts[r.error_category] > 1)

    res_times = [r.resolution_time_minutes for r in rows if r.resolution_time_minutes is not None]
    avg_res_time = round(sum(res_times) / len(res_times), 1) if res_times else None

    feedback_rows = [r for r in rows if r.solution_worked is not None]
    success_rate = (
        round((sum(1 for r in feedback_rows if r.solution_worked) / len(feedback_rows)) * 100, 1)
        if feedback_rows
        else None
    )

    ai_recs_count = 0
    for r in rows:
        try:
            ai_recs_count += len(json.loads(r.recommended_steps_json or "[]"))
        except Exception:
            pass

    severity_counter = Counter(r.severity for r in rows)
    severity_distribution = [
        {"name": sev, "value": severity_counter.get(sev, 0)}
        for sev in ("critical", "high", "medium", "low")
    ]

    cat_resolved: Dict[str, int] = defaultdict(int)
    for r in rows:
        if r.resolution_status == "resolved":
            cat_resolved[r.error_category] += 1

    category_distribution = [
        {"category": cat, "count": cnt, "resolved": cat_resolved.get(cat, 0)}
        for cat, cnt in category_counts.most_common(8)
    ]

    trends_map: Dict[str, Dict[str, int]] = defaultdict(
        lambda: {"total": 0, "resolved": 0, "recurring": 0}
    )
    for r in rows:
        day = r.created_at.strftime("%Y-%m-%d")
        trends_map[day]["total"] += 1
        if r.resolution_status == "resolved":
            trends_map[day]["resolved"] += 1
        if category_counts[r.error_category] > 1:
            trends_map[day]["recurring"] += 1

    incident_trends = [
        {"date": day, **counts} for day, counts in sorted(trends_map.items())
    ]

    recent_activity = [record_to_response(r).model_dump() for r in rows[:6]]

    return {
        "total_incidents": total,
        "active_incidents": active,
        "resolved_incidents": resolved,
        "failed_incidents": failed,
        "recurring_incidents": recurring,
        "avg_resolution_time_minutes": avg_res_time,
        "successful_resolution_rate": success_rate,
        "ai_recommendations_count": ai_recs_count,
        "hindsight_synced_count": hindsight_synced,
        "severity_distribution": severity_distribution,
        "category_distribution": category_distribution,
        "incident_trends": incident_trends,
        "recent_activity": recent_activity,
    }
