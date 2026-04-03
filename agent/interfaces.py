"""
Abstract interfaces for the observability agent components.
Concrete implementations live in analyzer.py, metrics.py, alerting.py,
notifier.py, and scheduler.py.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any


class LogAnalyzerInterface(ABC):
    @abstractmethod
    def analyze_logs(self, since: datetime) -> dict[str, Any]:
        """
        Fetch logs since `since`, run local heuristics, and optionally
        call Gemini for deeper analysis.

        Returns:
            {
                "local_check": {"total": int, "errors": int, "error_rate": float, ...},
                "gemini_analysis": dict | None
            }
        """
        ...


class MetricsEngineInterface(ABC):
    @abstractmethod
    def compute_and_store_metrics(self) -> dict[str, Any]:
        """
        Aggregate raw logs into metrics and write them to the metrics table.

        Returns a summary dict with keys:
            error_rate, total_requests, latency, requests_per_minute,
            endpoint_error_rates, log_level_counts
        """
        ...


class AlertManagerInterface(ABC):
    @abstractmethod
    def evaluate_alerts(
        self,
        metrics_summary: dict[str, Any],
        analysis_result: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """
        Evaluate static threshold rules and Gemini-powered dynamic rules.
        Persists new alerts, deduplicates against open alerts.

        Returns the list of newly created alert rows.
        """
        ...


class NotifierInterface(ABC):
    @abstractmethod
    def notify_new_alerts(self, alerts: list[dict[str, Any]]) -> None:
        """
        Send email notifications for a batch of newly created alerts
        and mark each as notified in the database.
        """
        ...


class AgentSchedulerInterface(ABC):
    @abstractmethod
    def run_cycle(self, last_run: datetime) -> datetime:
        """
        Execute one full agent cycle:
          1. Analyse logs
          2. Compute and store metrics
          3. Evaluate alert rules
          4. Send notifications
          5. Log agent activity

        Returns the cycle-start timestamp (used as `since` for the next cycle).
        """
        ...

    @abstractmethod
    def main(self) -> None:
        """Initialise the DB pool and run the loop until shutdown signal."""
        ...
