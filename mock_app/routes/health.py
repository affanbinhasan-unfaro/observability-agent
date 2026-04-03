from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from db.connection import get_db
from mock_app.log_emitter import create_log_entry, emit_log

router = APIRouter()


@router.get("/health")
async def health_check(db: AsyncSession = Depends(get_db)) -> dict:
    entry = create_log_entry(
        level="INFO",
        service="mock-app",
        endpoint="/health",
        status_code=200,
        response_time_ms=1.0,
        message="Health check OK",
    )
    await emit_log(db, entry)
    return {"status": "ok"}
