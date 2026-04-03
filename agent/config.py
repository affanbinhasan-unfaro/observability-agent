"""
Configuration for the Observability Agent.
Reads from the same .env file used by the rest of the application.
All variable names match the root config.py / .env.example.
"""

import json
import os
from pathlib import Path

from dotenv import load_dotenv

# Load the root .env (observability-agent/.env) regardless of working directory
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# ─── PostgreSQL ───────────────────────────────────────────────
# Same DATABASE_URL used by the main app (postgresql+asyncpg://...)
# connection.py strips the +asyncpg driver prefix for psycopg2.
DATABASE_URL: str = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/observability",
)

# ─── Gemini API ───────────────────────────────────────────────
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# ─── Agent Settings ───────────────────────────────────────────
# AGENT_POLL_INTERVAL_SECONDS — matches .env key used by the main app
AGENT_LOOP_INTERVAL_SECONDS: int = int(os.getenv("AGENT_POLL_INTERVAL_SECONDS", 30))
LOG_QUERY_LOOKBACK_SECONDS: int = int(os.getenv("LOG_LOOKBACK", 300))
METRICS_WINDOW_SECONDS: int = int(os.getenv("METRICS_WINDOW", 300))

# ─── Alert Thresholds (static rules) ─────────────────────────
ALERT_ERROR_RATE_MEDIUM: float = float(os.getenv("ALERT_ERROR_RATE_MEDIUM", 0.05))
ALERT_ERROR_RATE_CRITICAL: float = float(os.getenv("ALERT_ERROR_RATE_CRITICAL", 0.15))
ALERT_P99_LATENCY_HIGH_MS: float = float(os.getenv("ALERT_P99_LATENCY_HIGH", 2000))
ALERT_CRITICAL_LOG_WINDOW_SECONDS: int = int(os.getenv("ALERT_CRITICAL_LOG_WINDOW", 300))

# ─── Email / SMTP ─────────────────────────────────────────────
SMTP_HOST: str = os.getenv("SMTP_HOST", "localhost")
SMTP_PORT: int = int(os.getenv("SMTP_PORT", 1025))
SMTP_USER: str = os.getenv("SMTP_USER", "")
SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
SMTP_USE_TLS: bool = os.getenv("SMTP_USE_TLS", "false").lower() == "true"

# ALERT_FROM_EMAIL — dedicated from address, matches .env key
ALERT_FROM_EMAIL: str = os.getenv("ALERT_FROM_EMAIL", "agent@observability.local")

# ALERT_TO_EMAILS is stored as a JSON list in .env: ["email@x.com"]
_raw_recipients: str = os.getenv("ALERT_TO_EMAILS", '["ops@observability.local"]')
try:
    ALERT_RECIPIENTS: list[str] = json.loads(_raw_recipients)
except (json.JSONDecodeError, TypeError):
    ALERT_RECIPIENTS = [e.strip() for e in _raw_recipients.split(",") if e.strip()]
