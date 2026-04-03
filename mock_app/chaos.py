import asyncio
import random
from datetime import datetime, timezone
from typing import Any
import uuid

from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from config import settings


class ChaosState:
    enabled: bool = settings.CHAOS_ENABLED
    error_rate: float = settings.CHAOS_ERROR_RATE
    slow_rate: float = settings.CHAOS_SLOW_RATE
    max_delay_ms: int = settings.CHAOS_MAX_DELAY_MS
    overrides: dict[str, Any] = {}


_state = ChaosState()


def get_chaos_state() -> ChaosState:
    return _state


def should_inject_error() -> bool:
    if not _state.enabled:
        return False
    rate = _state.overrides.get("error_rate", _state.error_rate)
    return random.random() < rate


def should_inject_delay() -> tuple[bool, int]:
    if not _state.enabled:
        return False, 0
    rate = _state.overrides.get("slow_rate", _state.slow_rate)
    max_delay = _state.overrides.get("max_delay_ms", _state.max_delay_ms)
    if random.random() < rate:
        delay = random.randint(500, max(500, max_delay))
        return True, delay
    return False, 0


def get_error_response() -> tuple[int, str]:
    options = [
        (500, "Internal server error"),
        (502, "Bad gateway"),
        (503, "Service unavailable"),
    ]
    return random.choice(options)


async def _log_chaos_error(path: str, status_code: int, message: str) -> None:
    """Write an ERROR log entry when chaos injects an error response."""
    try:
        from db.connection import AsyncSessionLocal
        from db.queries import insert_log
        level = "CRITICAL" if status_code == 503 else "ERROR"
        log_data = {
            "timestamp": datetime.now(tz=timezone.utc),
            "level": level,
            "service": "chaos-engine",
            "endpoint": path,
            "status_code": status_code,
            "response_time_ms": random.uniform(10, 100),
            "message": f"Chaos injected {status_code}: {message}",
            "trace_id": str(uuid.uuid4()),
            "metadata_": {"chaos": True, "injected_error": message},
        }
        async with AsyncSessionLocal() as session:
            await insert_log(session, log_data)
    except Exception:
        pass  # Never let logging failure crash the middleware


class ChaosMiddleware:
    """Pure ASGI middleware — avoids BaseHTTPMiddleware task-spawning issues with asyncpg."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path: str = scope.get("path", "")
        if path.startswith("/health") or path.startswith("/admin"):
            await self.app(scope, receive, send)
            return

        inject_delay, delay_ms = should_inject_delay()
        if inject_delay:
            await asyncio.sleep(delay_ms / 1000)

        if should_inject_error():
            status_code, message = get_error_response()
            # Write a log entry for the chaos-injected error
            await _log_chaos_error(path, status_code, message)
            response = JSONResponse(
                status_code=status_code,
                content={"detail": message, "chaos": True},
            )
            await response(scope, receive, send)
            return

        await self.app(scope, receive, send)
