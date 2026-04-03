from pydantic import computed_field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ── Database ─────────────────────────────────────────
    DATABASE_URL: str

    @computed_field  # type: ignore[misc]
    @property
    def DATABASE_URL_SYNC(self) -> str:
        """Sync URL derived from DATABASE_URL — do not set manually."""
        return (
            self.DATABASE_URL
            .replace("postgresql+asyncpg://", "postgresql://")
            .replace("postgresql+psycopg2://", "postgresql://")
        )

    # ── Mock App ──────────────────────────────────────────
    MOCK_APP_HOST: str
    MOCK_APP_PORT: int

    # ── Chaos Engine ──────────────────────────────────────
    CHAOS_ENABLED: bool
    CHAOS_ERROR_RATE: float
    CHAOS_SLOW_RATE: float
    CHAOS_MAX_DELAY_MS: int

    # ── Agent ─────────────────────────────────────────────
    AGENT_POLL_INTERVAL_SECONDS: int
    LOG_LOOKBACK: int = 300
    METRICS_WINDOW: int = 300
    GEMINI_API_KEY: str
    GEMINI_MODEL: str

    # ── Email Notifications ───────────────────────────────
    SMTP_HOST: str
    SMTP_PORT: int
    SMTP_USER: str
    SMTP_PASSWORD: str
    SMTP_USE_TLS: bool
    ALERT_FROM_EMAIL: str
    ALERT_TO_EMAILS: list[str]

    # ── Dashboard API ─────────────────────────────────────
    DASHBOARD_API_HOST: str
    DASHBOARD_API_PORT: int

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


settings = Settings()
