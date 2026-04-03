"""
Alert Manager — Phase 3, Component 3.

Evaluates both static threshold rules and Gemini-powered dynamic rules
against current metrics and log-analysis results.
When an alert fires, it generates a human-readable summary via Gemini
and writes to the alerts table.
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from . import config
from . import queries
from .gemini_client import ask_gemini
from .interfaces import AlertManagerInterface

logger = logging.getLogger("agent.alerting")


# ═══════════════════════════════════════════════════════════════
# Static Rules
# ═══════════════════════════════════════════════════════════════

def _eval_static_rules(metrics_summary: dict) -> list[dict]:
    fired: list[dict] = []

    error_rate = metrics_summary.get("error_rate", 0)
    if error_rate >= config.ALERT_ERROR_RATE_CRITICAL:
        fired.append({
            "alert_name": "High Error Rate — CRITICAL",
            "severity": "CRITICAL",
            "condition": f"Error rate {error_rate:.2%} >= {config.ALERT_ERROR_RATE_CRITICAL:.0%} threshold",
        })
    elif error_rate >= config.ALERT_ERROR_RATE_MEDIUM:
        fired.append({
            "alert_name": "Elevated Error Rate",
            "severity": "MEDIUM",
            "condition": f"Error rate {error_rate:.2%} >= {config.ALERT_ERROR_RATE_MEDIUM:.0%} threshold",
        })

    p99 = (metrics_summary.get("latency") or {}).get("p99")
    if p99 is not None and p99 > config.ALERT_P99_LATENCY_HIGH_MS:
        fired.append({
            "alert_name": "P99 Latency Spike",
            "severity": "HIGH",
            "condition": f"P99 latency {p99:.0f}ms > {config.ALERT_P99_LATENCY_HIGH_MS:.0f}ms threshold",
        })

    since_critical = datetime.now(timezone.utc) - timedelta(
        seconds=config.ALERT_CRITICAL_LOG_WINDOW_SECONDS
    )
    if queries.has_critical_logs(since_critical):
        fired.append({
            "alert_name": "Critical Log Detected",
            "severity": "HIGH",
            "condition": f"CRITICAL-level log in the last {config.ALERT_CRITICAL_LOG_WINDOW_SECONDS}s",
        })

    for ep in metrics_summary.get("endpoint_error_rates", []):
        ep_rate = float(ep.get("error_rate", 0))
        if ep_rate >= config.ALERT_ERROR_RATE_CRITICAL:
            fired.append({
                "alert_name": f"Endpoint {ep['endpoint']} Error Spike",
                "severity": "HIGH",
                "condition": f"{ep['endpoint']} error rate {ep_rate:.2%} >= {config.ALERT_ERROR_RATE_CRITICAL:.0%}",
            })

    return fired


# ═══════════════════════════════════════════════════════════════
# Dynamic (Gemini-Powered) Rules
# ═══════════════════════════════════════════════════════════════

def _eval_dynamic_rules(analysis_result: dict) -> list[dict]:
    fired: list[dict] = []

    gemini = analysis_result.get("gemini_analysis")
    if not gemini or not gemini.get("anomalies_detected"):
        return fired

    severity_map = {"LOW": "LOW", "MEDIUM": "MEDIUM", "HIGH": "HIGH", "CRITICAL": "CRITICAL"}
    gemini_severity = severity_map.get(gemini.get("severity", ""), "MEDIUM")

    for anomaly in gemini.get("anomalies", []):
        fired.append({
            "alert_name": f"AI-Detected: {anomaly.get('type', 'unknown')}",
            "severity": gemini_severity,
            "condition": anomaly.get("description", "Gemini detected an anomaly"),
        })

    return fired


# ═══════════════════════════════════════════════════════════════
# Summary generation
# ═══════════════════════════════════════════════════════════════

def _generate_alert_summary(alert: dict, metrics_summary: dict) -> str:
    prompt = f"""\
An observability alert just fired. Write a concise, actionable summary
for an on-call engineer.

Alert name : {alert['alert_name']}
Severity   : {alert['severity']}
Condition  : {alert['condition']}

Current metrics snapshot:
- Error rate       : {metrics_summary.get('error_rate', 'N/A')}
- P50 / P95 / P99  : {metrics_summary.get('latency', {})}
- Requests/min     : {metrics_summary.get('requests_per_minute', 'N/A')}
- Log level counts : {metrics_summary.get('log_level_counts', {})}

Include:
1. What happened (1–2 sentences).
2. Likely impact on users.
3. Recommended immediate actions (bullet points).
"""
    try:
        return ask_gemini(prompt, temperature=0.3)
    except Exception as e:
        logger.error("Summary generation failed: %s", e)
        return f"[Auto-summary unavailable] {alert['condition']}"


# ═══════════════════════════════════════════════════════════════
# Deduplication
# ═══════════════════════════════════════════════════════════════

def _is_duplicate(alert_name: str, open_alerts: list[dict]) -> bool:
    return any(a["alert_name"] == alert_name for a in open_alerts)


# ═══════════════════════════════════════════════════════════════
# Public API
# ═══════════════════════════════════════════════════════════════

def evaluate_alerts(
    metrics_summary: dict[str, Any],
    analysis_result: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Run all alert rules, deduplicate against open alerts, generate summaries,
    and persist new alerts. Returns the list of newly created alert rows.
    """
    candidates = _eval_static_rules(metrics_summary) + _eval_dynamic_rules(analysis_result)

    if not candidates:
        logger.info("No alert rules fired this cycle.")
        return []

    open_alerts = queries.get_open_alerts()
    new_alerts: list[dict] = []

    for candidate in candidates:
        if _is_duplicate(candidate["alert_name"], open_alerts):
            logger.debug("Skipping duplicate alert: %s", candidate["alert_name"])
            continue

        summary = _generate_alert_summary(candidate, metrics_summary)

        alert_id = queries.insert_alert(
            alert_name=candidate["alert_name"],
            severity=candidate["severity"],
            condition=candidate["condition"],
            summary=summary,
        )

        alert_row = {**candidate, "id": alert_id, "summary": summary}
        new_alerts.append(alert_row)
        logger.warning(
            "ALERT [%s] %s — %s",
            candidate["severity"],
            candidate["alert_name"],
            candidate["condition"],
        )

    queries.resolve_stale_alerts(older_than_minutes=30)

    queries.log_agent_activity("alert_evaluation", {
        "candidates": len(candidates),
        "new_alerts": len(new_alerts),
        "deduplicated": len(candidates) - len(new_alerts),
    })

    return new_alerts


class AlertManager(AlertManagerInterface):
    """Concrete implementation — thin wrapper around the module-level function."""

    def evaluate_alerts(
        self,
        metrics_summary: dict[str, Any],
        analysis_result: dict[str, Any],
    ) -> list[dict[str, Any]]:
        return evaluate_alerts(metrics_summary, analysis_result)
