from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from db.queries import (
    get_latest_metrics,
    get_log_counts_by_level,
    get_recent_alerts,
    get_recent_logs,
    insert_alert,
    insert_log,
    insert_logs_batch,
    insert_metric,
    update_alert_status,
)

pytestmark = pytest.mark.asyncio

# ─── helpers ──────────────────────────────────────────────────────────────────

def make_log(level: str = "INFO", minutes_ago: int = 0) -> dict:
    return {
        "timestamp": datetime.now(tz=timezone.utc) - timedelta(minutes=minutes_ago),
        "level": level,
        "service": "test-service",
        "endpoint": "/test",
        "status_code": 200,
        "response_time_ms": 50.0,
        "message": f"Test log at -{minutes_ago}m",
        "trace_id": "00000000-0000-0000-0000-000000000001",
        "metadata_": {},
    }


def make_metric(name: str = "error_rate", value: float = 0.05) -> dict:
    return {
        "metric_name": name,
        "metric_value": value,
        "dimensions": {},
        "window_seconds": 300,
    }


def make_alert(name: str = "Test Alert") -> dict:
    return {
        "alert_name": name,
        "severity": "MEDIUM",
        "condition": "error_rate > 0.05",
        "summary": "Test alert summary",
    }


# ─── schema tests ─────────────────────────────────────────────────────────────

async def test_logs_table_exists(db_session: AsyncSession):
    result = await db_session.execute(
        text("SELECT column_name FROM information_schema.columns WHERE table_name='logs'")
    )
    cols = {row[0] for row in result}
    expected = {"id", "timestamp", "level", "service", "endpoint",
                "status_code", "response_time_ms", "message", "trace_id", "metadata"}
    assert expected.issubset(cols)


async def test_metrics_table_exists(db_session: AsyncSession):
    result = await db_session.execute(
        text("SELECT column_name FROM information_schema.columns WHERE table_name='metrics'")
    )
    cols = {row[0] for row in result}
    assert {"id", "timestamp", "metric_name", "metric_value", "dimensions", "window_seconds"}.issubset(cols)


async def test_alerts_table_exists(db_session: AsyncSession):
    result = await db_session.execute(
        text("SELECT column_name FROM information_schema.columns WHERE table_name='alerts'")
    )
    cols = {row[0] for row in result}
    assert {"id", "created_at", "alert_name", "severity", "condition", "summary", "status", "notified"}.issubset(cols)


async def test_agent_activity_table_exists(db_session: AsyncSession):
    result = await db_session.execute(
        text("SELECT column_name FROM information_schema.columns WHERE table_name='agent_activity'")
    )
    cols = {row[0] for row in result}
    assert {"id", "timestamp", "action", "details"}.issubset(cols)


# ─── log query tests ──────────────────────────────────────────────────────────

async def test_insert_log_returns_id(db_session: AsyncSession):
    log_id = await insert_log(db_session, make_log())
    assert isinstance(log_id, int)
    assert log_id > 0


async def test_insert_logs_batch(db_session: AsyncSession):
    logs = [make_log() for _ in range(5)]
    ids = await insert_logs_batch(db_session, logs)
    assert len(ids) == 5
    assert all(isinstance(i, int) and i > 0 for i in ids)


async def test_get_recent_logs_filters_by_time(db_session: AsyncSession):
    await insert_log(db_session, make_log(minutes_ago=0))
    await insert_log(db_session, make_log(minutes_ago=60))
    logs = await get_recent_logs(db_session, minutes=5)
    # All returned logs should be within the last 5 minutes
    cutoff = datetime.now(tz=timezone.utc) - timedelta(minutes=5)
    for log in logs:
        assert log.timestamp >= cutoff


async def test_get_recent_logs_filters_by_level(db_session: AsyncSession):
    await insert_log(db_session, make_log(level="INFO"))
    await insert_log(db_session, make_log(level="ERROR"))
    logs = await get_recent_logs(db_session, minutes=5, level="ERROR")
    assert all(log.level == "ERROR" for log in logs)


async def test_get_log_counts_by_level(db_session: AsyncSession):
    for _ in range(3):
        await insert_log(db_session, make_log(level="INFO"))
    for _ in range(2):
        await insert_log(db_session, make_log(level="ERROR"))
    await insert_log(db_session, make_log(level="CRITICAL"))

    counts = await get_log_counts_by_level(db_session, minutes=5)
    assert counts.get("INFO", 0) >= 3
    assert counts.get("ERROR", 0) >= 2
    assert counts.get("CRITICAL", 0) >= 1


# ─── metric query tests ───────────────────────────────────────────────────────

async def test_insert_metric(db_session: AsyncSession):
    metric_id = await insert_metric(db_session, make_metric())
    assert isinstance(metric_id, int)
    assert metric_id > 0


async def test_get_latest_metrics(db_session: AsyncSession):
    await insert_metric(db_session, make_metric("latency_p95", 120.0))
    await insert_metric(db_session, make_metric("throughput", 500.0))
    await insert_metric(db_session, make_metric("error_rate_v2", 0.02))
    metrics = await get_latest_metrics(db_session)
    names = {m.metric_name for m in metrics}
    assert {"latency_p95", "throughput", "error_rate_v2"}.issubset(names)


# ─── alert query tests ────────────────────────────────────────────────────────

async def test_insert_alert(db_session: AsyncSession):
    alert_id = await insert_alert(db_session, make_alert())
    assert isinstance(alert_id, int)
    assert alert_id > 0


async def test_get_recent_alerts(db_session: AsyncSession):
    for i in range(5):
        await insert_alert(db_session, make_alert(f"Alert {i}"))
    alerts = await get_recent_alerts(db_session, limit=3)
    assert len(alerts) == 3


async def test_update_alert_status(db_session: AsyncSession):
    alert_id = await insert_alert(db_session, make_alert("StatusTest"))
    result = await update_alert_status(db_session, alert_id, "RESOLVED")
    assert result is True
    from sqlalchemy import select
    from db.models import Alert
    row = (await db_session.execute(select(Alert).where(Alert.id == alert_id))).scalar_one()
    assert row.status == "RESOLVED"


async def test_metadata_jsonb_stores_and_retrieves(db_session: AsyncSession):
    meta = {"key": "value", "nested": {"a": 1}}
    log_data = make_log()
    log_data["metadata_"] = meta
    log_id = await insert_log(db_session, log_data)

    from sqlalchemy import select
    from db.models import Log
    row = (await db_session.execute(select(Log).where(Log.id == log_id))).scalar_one()
    assert row.metadata_ == meta


async def test_indexes_exist(db_session: AsyncSession):
    result = await db_session.execute(
        text("""
            SELECT indexname FROM pg_indexes
            WHERE schemaname = 'public'
            AND tablename IN ('logs', 'metrics', 'alerts')
        """)
    )
    index_names = {row[0] for row in result}
    expected = {
        "idx_logs_timestamp",
        "idx_logs_level",
        "idx_metrics_timestamp",
        "idx_metrics_metric_name",
        "idx_alerts_created_at",
    }
    assert expected.issubset(index_names), f"Missing indexes: {expected - index_names}"
