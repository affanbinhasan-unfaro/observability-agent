from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from db.connection import get_db
from db.queries import get_recent_alerts, get_latest_metrics, get_log_counts_by_level

router = APIRouter(prefix="/api/dashboard")


@router.get("/alerts")
async def dashboard_alerts(db: AsyncSession = Depends(get_db)) -> dict:
    alerts = await get_recent_alerts(db, limit=20)
    return {
        "alerts": [
            {
                "id": a.id,
                "created_at": a.created_at.isoformat(),
                "alert_name": a.alert_name,
                "severity": a.severity,
                "condition": a.condition,
                "summary": a.summary,
                "status": a.status,
            }
            for a in alerts
        ]
    }


@router.get("/metrics")
async def dashboard_metrics(db: AsyncSession = Depends(get_db)) -> dict:
    rows = await get_latest_metrics(db)
    metrics: dict[str, float] = {r.metric_name: r.metric_value for r in rows}
    # Ensure expected keys always exist
    defaults = {"error_rate": 0.0, "p95_latency": 0.0, "request_count": 0.0}
    return {"metrics": {**defaults, **metrics}}


@router.get("/log-summary")
async def dashboard_log_summary(db: AsyncSession = Depends(get_db)) -> dict:
    counts = await get_log_counts_by_level(db, minutes=60)
    return {
        "log_counts": {
            "INFO": counts.get("INFO", 0),
            "WARN": counts.get("WARN", 0),
            "ERROR": counts.get("ERROR", 0),
            "CRITICAL": counts.get("CRITICAL", 0),
        },
        "time_range_minutes": 60,
    }
