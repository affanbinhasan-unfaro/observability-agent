from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import Row, func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import AgentActivity, Alert, Log, Metric


async def insert_log(session: AsyncSession, log_data: dict[str, Any]) -> int:
    log = Log(**log_data)
    session.add(log)
    await session.commit()
    await session.refresh(log)
    return log.id


async def insert_logs_batch(session: AsyncSession, logs: list[dict[str, Any]]) -> list[int]:
    log_objs = [Log(**d) for d in logs]
    session.add_all(log_objs)
    await session.commit()
    for obj in log_objs:
        await session.refresh(obj)
    return [obj.id for obj in log_objs]


async def get_recent_logs(
    session: AsyncSession,
    minutes: int = 5,
    level: str | None = None,
) -> list[Row]:
    cutoff = datetime.now(tz=timezone.utc) - timedelta(minutes=minutes)
    stmt = select(Log).where(Log.timestamp >= cutoff)
    if level is not None:
        stmt = stmt.where(Log.level == level)
    stmt = stmt.order_by(Log.timestamp.desc())
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_log_counts_by_level(
    session: AsyncSession,
    minutes: int = 60,
) -> dict[str, int]:
    cutoff = datetime.now(tz=timezone.utc) - timedelta(minutes=minutes)
    stmt = (
        select(Log.level, func.count(Log.id).label("cnt"))
        .where(Log.timestamp >= cutoff)
        .group_by(Log.level)
    )
    result = await session.execute(stmt)
    return {row.level: row.cnt for row in result}


async def insert_metric(session: AsyncSession, metric_data: dict[str, Any]) -> int:
    metric = Metric(**metric_data)
    session.add(metric)
    await session.commit()
    await session.refresh(metric)
    return metric.id


async def get_latest_metrics(session: AsyncSession) -> list[Row]:
    # Get latest value per metric_name using a subquery
    subq = (
        select(Metric.metric_name, func.max(Metric.timestamp).label("max_ts"))
        .group_by(Metric.metric_name)
        .subquery()
    )
    stmt = select(Metric).join(
        subq,
        (Metric.metric_name == subq.c.metric_name)
        & (Metric.timestamp == subq.c.max_ts),
    )
    result = await session.execute(stmt)
    return result.scalars().all()


async def insert_alert(session: AsyncSession, alert_data: dict[str, Any]) -> int:
    alert = Alert(**alert_data)
    session.add(alert)
    await session.commit()
    await session.refresh(alert)
    return alert.id


async def get_recent_alerts(session: AsyncSession, limit: int = 20) -> list[Row]:
    stmt = select(Alert).order_by(Alert.created_at.desc()).limit(limit)
    result = await session.execute(stmt)
    return result.scalars().all()


async def update_alert_status(
    session: AsyncSession, alert_id: int, status: str
) -> bool:
    stmt = update(Alert).where(Alert.id == alert_id).values(status=status)
    result = await session.execute(stmt)
    await session.commit()
    return result.rowcount > 0


async def insert_agent_activity(
    session: AsyncSession, action: str, details: dict[str, Any]
) -> int:
    activity = AgentActivity(action=action, details=details)
    session.add(activity)
    await session.commit()
    await session.refresh(activity)
    return activity.id
