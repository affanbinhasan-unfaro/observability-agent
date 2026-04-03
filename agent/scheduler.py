"""
Agent Scheduler — the main orchestration loop.

Ties together the log analyzer, metrics engine, alert manager, and notifier.
Runs every AGENT_POLL_INTERVAL_SECONDS (configured in .env).

Usage (from the observability-agent/ directory):
    python -m agent.scheduler
"""

import logging
import signal
import time
from datetime import datetime, timedelta, timezone

from . import config
from .connection import close_pool, init_pool
from . import queries
from .analyzer import analyze_logs
from .metrics import compute_and_store_metrics
from .alerting import evaluate_alerts
from .notifier import notify_new_alerts
from .interfaces import AgentSchedulerInterface

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(name)-22s │ %(levelname)-7s │ %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("agent.scheduler")

_running = True


def _shutdown(signum, frame) -> None:
    global _running
    logger.info("Shutdown signal received — finishing current cycle…")
    _running = False


signal.signal(signal.SIGINT, _shutdown)
signal.signal(signal.SIGTERM, _shutdown)


def run_cycle(last_run: datetime) -> datetime:
    """
    Execute one full agent cycle:
      1. Analyse logs (local + Gemini)
      2. Compute & store metrics
      3. Evaluate alert rules
      4. Send notifications for new alerts
      5. Log agent activity

    Returns the cycle-start timestamp (used as `since` for the next cycle).
    """
    cycle_start = datetime.now(timezone.utc)
    logger.info("=" * 60)
    logger.info("Agent cycle starting  (logs since %s)", last_run.strftime("%H:%M:%S"))

    try:
        logger.info("-- Step 1: Log Analysis --")
        analysis_result = analyze_logs(since=last_run)

        logger.info("-- Step 2: Metrics Computation --")
        metrics_summary = compute_and_store_metrics()

        logger.info("-- Step 3: Alert Evaluation --")
        new_alerts = evaluate_alerts(metrics_summary, analysis_result)

        if new_alerts:
            logger.info("-- Step 4: Sending %d notification(s) --", len(new_alerts))
            notify_new_alerts(new_alerts)
        else:
            logger.info("-- Step 4: No new alerts — no notifications --")

        queries.log_agent_activity("cycle_complete", {
            "duration_ms": (datetime.now(timezone.utc) - cycle_start).total_seconds() * 1000,
            "logs_analysed": analysis_result.get("local_check", {}).get("total", 0),
            "alerts_fired": len(new_alerts),
            "error_rate": metrics_summary.get("error_rate"),
        })

    except Exception as e:
        logger.exception("Cycle failed: %s", e)
        queries.log_agent_activity("cycle_error", {"error": str(e)})

    elapsed = (datetime.now(timezone.utc) - cycle_start).total_seconds()
    logger.info("Cycle complete in %.1fs", elapsed)
    return cycle_start


def main() -> None:
    """Initialise the DB pool and run the loop until shutdown signal."""
    logger.info("Observability Agent starting up...")
    logger.info("   Loop interval : %ds", config.AGENT_LOOP_INTERVAL_SECONDS)
    logger.info("   Metrics window: %ds", config.METRICS_WINDOW_SECONDS)
    logger.info("   Gemini model  : %s", config.GEMINI_MODEL)
    logger.info("   SMTP configured: %s", bool(config.SMTP_USER))

    init_pool()

    last_run = datetime.now(timezone.utc) - timedelta(seconds=config.LOG_QUERY_LOOKBACK_SECONDS)

    try:
        while _running:
            last_run = run_cycle(last_run)
            for _ in range(config.AGENT_LOOP_INTERVAL_SECONDS):
                if not _running:
                    break
                time.sleep(1)
    finally:
        logger.info("Shutting down — closing DB pool...")
        close_pool()
        logger.info("Agent stopped.")


class AgentScheduler(AgentSchedulerInterface):
    """Concrete implementation — thin wrapper around the module-level functions."""

    def run_cycle(self, last_run: datetime) -> datetime:
        return run_cycle(last_run)

    def main(self) -> None:
        main()


if __name__ == "__main__":
    main()
