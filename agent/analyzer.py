"""
Log Analyzer — Phase 3, Component 1.

Reads recent logs from Postgres, detects basic patterns locally,
and sends batches to Gemini for deeper anomaly detection and root-cause analysis.
"""

import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from . import config
from . import queries
from .gemini_client import ask_gemini_json
from .interfaces import LogAnalyzerInterface

logger = logging.getLogger("agent.analyzer")

_SYSTEM_PROMPT = """You are an expert Site Reliability Engineer (SRE) analysing application logs.
You will receive a batch of structured JSON logs from a backend service.

Your job:
1. Identify anomalies — error spikes, latency degradation, unusual status-code distributions.
2. Detect patterns — cascading failures, gradual degradation, repeated error clusters.
3. Suggest a probable root cause when possible.

Respond ONLY with a JSON object:
{
  "anomalies_detected": true/false,
  "severity": "NONE" | "LOW" | "MEDIUM" | "HIGH" | "CRITICAL",
  "anomalies": [
    {
      "type": "short label, e.g. error_spike, latency_degradation, cascading_failure",
      "description": "Plain English explanation",
      "affected_endpoints": ["/api/orders"],
      "probable_root_cause": "Best guess at what is wrong"
    }
  ],
  "summary": "One-paragraph overall assessment"
}
"""


def _prepare_log_batch(logs: list[dict], max_logs: int = 100) -> str:
    trimmed = logs[-max_logs:]
    compact = []
    for log in trimmed:
        compact.append({
            "ts": log["timestamp"].isoformat() if isinstance(log["timestamp"], datetime) else str(log["timestamp"]),
            "level": log["level"],
            "endpoint": log.get("endpoint"),
            "status": log.get("status_code"),
            "ms": log.get("response_time_ms"),
            "msg": (log.get("message") or "")[:200],
            "svc": log.get("service"),
        })
    return json.dumps(compact, default=str)


def _quick_local_check(logs: list[dict]) -> dict:
    if not logs:
        return {"empty": True, "needs_gemini": False}

    total = len(logs)
    errors = sum(1 for l in logs if (l.get("status_code") or 0) >= 500)
    criticals = sum(1 for l in logs if l.get("level") == "CRITICAL")
    avg_latency = (
        sum(l["response_time_ms"] for l in logs if l.get("response_time_ms"))
        / max(sum(1 for l in logs if l.get("response_time_ms")), 1)
    )
    error_rate = errors / total if total else 0

    needs_gemini = (
        error_rate > 0.03
        or criticals > 0
        or avg_latency > 1000
        or total > 50
    )

    return {
        "empty": False,
        "total": total,
        "errors": errors,
        "criticals": criticals,
        "error_rate": round(error_rate, 4),
        "avg_latency_ms": round(avg_latency, 1),
        "needs_gemini": needs_gemini,
    }


def analyze_logs(since: datetime | None = None) -> dict[str, Any]:
    """
    Main entry point. Fetches recent logs, runs local checks, and optionally
    calls Gemini for deeper analysis.
    """
    if since is None:
        since = datetime.now(timezone.utc) - timedelta(seconds=config.LOG_QUERY_LOOKBACK_SECONDS)

    logs = queries.get_recent_logs(since)
    local = _quick_local_check(logs)

    result: dict[str, Any] = {"local_check": local, "gemini_analysis": None}

    if local.get("empty"):
        logger.info("No new logs since %s — skipping analysis.", since.isoformat())
        queries.log_agent_activity("log_analysis", {"status": "no_new_logs"})
        return result

    logger.info(
        "Analysing %d logs (errors=%d, criticals=%d, avg_latency=%.0fms)",
        local["total"], local["errors"], local["criticals"], local["avg_latency_ms"],
    )

    if not local["needs_gemini"]:
        logger.info("Local check looks normal — skipping Gemini call.")
        queries.log_agent_activity("log_analysis", {"status": "healthy", "local_check": local})
        return result

    try:
        batch_json = _prepare_log_batch(logs)
        prompt = (
            f"Here are the latest {len(logs)} application logs from the last "
            f"{config.LOG_QUERY_LOOKBACK_SECONDS} seconds:\n\n{batch_json}"
        )
        gemini_result = ask_gemini_json(prompt, system_instruction=_SYSTEM_PROMPT)
        result["gemini_analysis"] = gemini_result

        severity = gemini_result.get("severity", "NONE")
        logger.info("Gemini analysis severity: %s", severity)

        queries.log_agent_activity("log_analysis", {
            "status": "analysed",
            "local_check": local,
            "gemini_severity": severity,
            "anomalies_count": len(gemini_result.get("anomalies", [])),
        })

    except Exception as e:
        logger.error("Gemini log analysis failed: %s", e)
        queries.log_agent_activity("log_analysis", {
            "status": "gemini_error",
            "error": str(e),
            "local_check": local,
        })
        try:
            queries.insert_alert(
                alert_name="Gemini API Failure",
                severity="HIGH",
                condition="Gemini API call failed during log analysis",
                summary=f"Gemini log analysis failed: {str(e)[:500]}",
            )
            logger.warning("Alert created for Gemini API failure.")
        except Exception as alert_err:
            logger.error("Failed to create Gemini failure alert: %s", alert_err)

    return result


class LogAnalyzer(LogAnalyzerInterface):
    """Concrete implementation — thin wrapper around the module-level functions."""

    def analyze_logs(self, since: datetime) -> dict[str, Any]:
        return analyze_logs(since=since)
