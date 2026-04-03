"""
Reusable SQL queries for the observability agent (synchronous psycopg2).
This module is separate from db/queries.py which is async/SQLAlchemy.
"""

import json
from datetime import datetime, timedelta, timezone

from .connection import get_cursor


# ═══════════════════════════════════════════════════════════════
# READS — Logs
# ═══════════════════════════════════════════════════════════════

def get_recent_logs(since: datetime, limit: int = 500) -> list[dict]:
    """Fetch logs newer than `since`, ordered oldest-first."""
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT id, timestamp, level, service, endpoint,
                   status_code, response_time_ms, message, trace_id, metadata
            FROM logs
            WHERE timestamp > %s
            ORDER BY timestamp ASC
            LIMIT %s
            """,
            (since, limit),
        )
        return [dict(row) for row in cur.fetchall()]


def get_log_counts_by_level(since: datetime) -> dict[str, int]:
    """Return {level: count} for logs since a given time."""
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT level, COUNT(*) AS cnt
            FROM logs
            WHERE timestamp > %s
            GROUP BY level
            """,
            (since,),
        )
        return {row["level"]: row["cnt"] for row in cur.fetchall()}


def has_critical_logs(since: datetime) -> bool:
    """True if any CRITICAL-level log exists since the given time."""
    with get_cursor() as cur:
        cur.execute(
            "SELECT EXISTS(SELECT 1 FROM logs WHERE level = 'CRITICAL' AND timestamp > %s)",
            (since,),
        )
        return cur.fetchone()["exists"]


# ═══════════════════════════════════════════════════════════════
# READS — Metrics
# ═══════════════════════════════════════════════════════════════

def get_latest_metric(metric_name: str) -> dict | None:
    """Return the single most recent row for a given metric_name."""
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT * FROM metrics
            WHERE metric_name = %s
            ORDER BY timestamp DESC
            LIMIT 1
            """,
            (metric_name,),
        )
        row = cur.fetchone()
        return dict(row) if row else None


# ═══════════════════════════════════════════════════════════════
# WRITES — Metrics
# ═══════════════════════════════════════════════════════════════

def insert_metric(
    metric_name: str,
    metric_value: float,
    dimensions: dict | None = None,
    window_seconds: int = 300,
) -> None:
    """Insert a single computed metric row."""
    with get_cursor() as cur:
        cur.execute(
            """
            INSERT INTO metrics (timestamp, metric_name, metric_value, dimensions, window_seconds)
            VALUES (NOW(), %s, %s, %s, %s)
            """,
            (
                metric_name,
                metric_value,
                json.dumps(dimensions or {}),
                window_seconds,
            ),
        )


# ═══════════════════════════════════════════════════════════════
# WRITES — Alerts
# ═══════════════════════════════════════════════════════════════

def insert_alert(
    alert_name: str,
    severity: str,
    condition: str,
    summary: str,
) -> int:
    """Create a new alert. Returns the new alert id."""
    with get_cursor() as cur:
        cur.execute(
            """
            INSERT INTO alerts (created_at, alert_name, severity, condition, summary, status, notified)
            VALUES (NOW(), %s, %s, %s, %s, 'OPEN', FALSE)
            RETURNING id
            """,
            (alert_name, severity, condition, summary),
        )
        return cur.fetchone()["id"]


def mark_alert_notified(alert_id: int) -> None:
    """Flag an alert as having been emailed."""
    with get_cursor() as cur:
        cur.execute(
            "UPDATE alerts SET notified = TRUE WHERE id = %s",
            (alert_id,),
        )


def get_open_alerts() -> list[dict]:
    """All alerts with status = OPEN, newest first."""
    with get_cursor() as cur:
        cur.execute(
            "SELECT * FROM alerts WHERE status = 'OPEN' ORDER BY created_at DESC"
        )
        return [dict(row) for row in cur.fetchall()]


def resolve_stale_alerts(older_than_minutes: int = 30) -> None:
    """Auto-resolve OPEN alerts older than N minutes."""
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=older_than_minutes)
    with get_cursor() as cur:
        cur.execute(
            "UPDATE alerts SET status = 'RESOLVED' WHERE status = 'OPEN' AND created_at < %s",
            (cutoff,),
        )


# ═══════════════════════════════════════════════════════════════
# WRITES — Agent Activity
# ═══════════════════════════════════════════════════════════════

def log_agent_activity(action: str, details: dict | None = None) -> None:
    """Record what the agent just did."""
    with get_cursor() as cur:
        cur.execute(
            "INSERT INTO agent_activity (timestamp, action, details) VALUES (NOW(), %s, %s)",
            (action, json.dumps(details or {})),
        )


# ═══════════════════════════════════════════════════════════════
# Aggregate Queries — used by the Metrics Engine
# ═══════════════════════════════════════════════════════════════

def compute_error_rate(since: datetime) -> tuple[float, int]:
    """
    Returns (error_rate, total_requests) for logs since `since`.
    error_rate = count(status >= 500) / total.
    """
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT
                COUNT(*)::float AS total,
                COUNT(*) FILTER (WHERE status_code >= 500)::float AS errors
            FROM logs
            WHERE timestamp > %s AND status_code IS NOT NULL
            """,
            (since,),
        )
        row = cur.fetchone()
        total = row["total"] or 0
        errors = row["errors"] or 0
        rate = errors / total if total > 0 else 0.0
        return rate, int(total)


def compute_latency_percentiles(since: datetime) -> dict[str, float | None]:
    """Returns {"p50": …, "p95": …, "p99": …} in ms for logs since `since`."""
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT
                PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY response_time_ms) AS p50,
                PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY response_time_ms) AS p95,
                PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY response_time_ms) AS p99
            FROM logs
            WHERE timestamp > %s AND response_time_ms IS NOT NULL
            """,
            (since,),
        )
        row = cur.fetchone()
        return {"p50": row["p50"], "p95": row["p95"], "p99": row["p99"]}


def compute_throughput(since: datetime, window_seconds: int) -> float:
    """Requests per minute in the given window."""
    with get_cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) AS cnt FROM logs WHERE timestamp > %s",
            (since,),
        )
        count = cur.fetchone()["cnt"]
        minutes = window_seconds / 60.0
        return count / minutes if minutes > 0 else 0.0


def compute_error_rate_by_endpoint(since: datetime) -> list[dict]:
    """Per-endpoint error rate, only endpoints with >= 5 requests."""
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT
                endpoint,
                COUNT(*)::float AS total,
                COUNT(*) FILTER (WHERE status_code >= 500)::float AS errors,
                ROUND((COUNT(*) FILTER (WHERE status_code >= 500)::numeric
                       / NULLIF(COUNT(*), 0)), 4) AS error_rate
            FROM logs
            WHERE timestamp > %s AND status_code IS NOT NULL AND endpoint IS NOT NULL
            GROUP BY endpoint
            HAVING COUNT(*) >= 5
            ORDER BY error_rate DESC
            """,
            (since,),
        )
        return [dict(row) for row in cur.fetchall()]
