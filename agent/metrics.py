"""
Metrics Engine — Phase 3, Component 2.

Aggregates raw logs into computed metrics using SQL and stores results
in the `metrics` table. Runs every agent loop iteration.
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from . import config
from . import queries
from .interfaces import MetricsEngineInterface

logger = logging.getLogger("agent.metrics")


def compute_and_store_metrics() -> dict[str, Any]:
    """
    Compute all standard metrics for the current window and write them
    to the metrics table. Returns a summary dict for use by other components.
    """
    now = datetime.now(timezone.utc)
    window = config.METRICS_WINDOW_SECONDS
    since = now - timedelta(seconds=window)

    summary: dict[str, Any] = {"window_seconds": window}

    # ── 1. Global error rate ──────────────────────────────────
    error_rate, total_requests = queries.compute_error_rate(since)
    queries.insert_metric("error_rate", error_rate, window_seconds=window)
    # Dashboard expects "request_count" — store under that name
    queries.insert_metric("request_count", float(total_requests), window_seconds=window)
    summary["error_rate"] = error_rate
    summary["total_requests"] = total_requests
    logger.info(
        "Error rate: %.4f  (%d requests in %ds window)",
        error_rate, total_requests, window,
    )

    # ── 2. Latency percentiles ────────────────────────────────
    latencies = queries.compute_latency_percentiles(since)
    for pct_name, value in latencies.items():
        if value is not None:
            queries.insert_metric(f"{pct_name}_latency", value, window_seconds=window)
    summary["latency"] = latencies
    logger.info(
        "Latency p50=%.1f  p95=%.1f  p99=%.1f ms",
        latencies.get("p50") or 0,
        latencies.get("p95") or 0,
        latencies.get("p99") or 0,
    )

    # ── 3. Throughput (requests per minute) ───────────────────
    rpm = queries.compute_throughput(since, window)
    queries.insert_metric("requests_per_minute", rpm, window_seconds=window)
    summary["requests_per_minute"] = rpm

    # ── 4. Per-endpoint error rates ───────────────────────────
    per_endpoint = queries.compute_error_rate_by_endpoint(since)
    for row in per_endpoint:
        queries.insert_metric(
            "endpoint_error_rate",
            float(row["error_rate"]),
            dimensions={"endpoint": row["endpoint"]},
            window_seconds=window,
        )
    summary["endpoint_error_rates"] = per_endpoint

    # ── 5. Log-level distribution ─────────────────────────────
    level_counts = queries.get_log_counts_by_level(since)
    for level, count in level_counts.items():
        queries.insert_metric(
            "log_level_count",
            float(count),
            dimensions={"level": level},
            window_seconds=window,
        )
    summary["log_level_counts"] = level_counts

    return summary


class MetricsEngine(MetricsEngineInterface):
    """Concrete implementation — thin wrapper around the module-level function."""

    def compute_and_store_metrics(self) -> dict[str, Any]:
        return compute_and_store_metrics()
