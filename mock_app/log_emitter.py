import uuid
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from db.queries import insert_log


class LogEntry(BaseModel):
    timestamp: datetime
    level: str
    service: str
    endpoint: str
    status_code: int
    response_time_ms: float
    message: str
    trace_id: str
    metadata_: dict[str, Any] = {}


def create_log_entry(
    level: str,
    service: str,
    endpoint: str,
    status_code: int,
    response_time_ms: float,
    message: str,
    metadata: dict[str, Any] | None = None,
) -> LogEntry:
    return LogEntry(
        timestamp=datetime.now(tz=timezone.utc),
        level=level,
        service=service,
        endpoint=endpoint,
        status_code=status_code,
        response_time_ms=response_time_ms,
        message=message,
        trace_id=str(uuid.uuid4()),
        metadata_=metadata or {},
    )


async def emit_log(session: AsyncSession, entry: LogEntry) -> int:
    data = {
        "timestamp": entry.timestamp,
        "level": entry.level,
        "service": entry.service,
        "endpoint": entry.endpoint,
        "status_code": entry.status_code,
        "response_time_ms": entry.response_time_ms,
        "message": entry.message,
        "trace_id": entry.trace_id,
        "metadata_": entry.metadata_,
    }
    return await insert_log(session, data)
