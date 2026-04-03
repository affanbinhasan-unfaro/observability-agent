import asyncio
import random

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from db.connection import get_db
from mock_app.log_emitter import create_log_entry, emit_log

router = APIRouter()


class ProcessRequest(BaseModel):
    task: str
    priority: int = 1


@router.post("/api/process")
async def process_task(req: ProcessRequest, db: AsyncSession = Depends(get_db)) -> JSONResponse:
    await asyncio.sleep(random.uniform(0.05, 0.3))
    roll = random.random()

    if roll < 0.06:
        entry = create_log_entry(
            level="CRITICAL",
            service="process-service",
            endpoint="/api/process",
            status_code=500,
            response_time_ms=random.uniform(3000, 8000),
            message=f"Worker process crashed while executing task: {req.task}",
            metadata={"task": req.task, "priority": req.priority, "error": "worker_crash"},
        )
        await emit_log(db, entry)
        return JSONResponse(status_code=500, content={"detail": "Worker process crashed"})

    if roll < 0.20:
        entry = create_log_entry(
            level="ERROR",
            service="process-service",
            endpoint="/api/process",
            status_code=500,
            response_time_ms=random.uniform(500, 2000),
            message=f"Task failed after timeout: {req.task}",
            metadata={"task": req.task, "priority": req.priority, "error": "task_timeout"},
        )
        await emit_log(db, entry)
        return JSONResponse(status_code=500, content={"detail": "Task execution timeout"})

    if roll < 0.28:
        entry = create_log_entry(
            level="WARN",
            service="process-service",
            endpoint="/api/process",
            status_code=503,
            response_time_ms=random.uniform(50, 200),
            message=f"Task queue full, rejecting task: {req.task}",
            metadata={"task": req.task, "priority": req.priority, "error": "queue_full"},
        )
        await emit_log(db, entry)
        return JSONResponse(status_code=503, content={"detail": "Task queue full"})

    task_id = random.randint(10000, 99999)
    entry = create_log_entry(
        level="INFO",
        service="process-service",
        endpoint="/api/process",
        status_code=202,
        response_time_ms=random.uniform(50, 300),
        message=f"Task {task_id} queued: {req.task}",
        metadata={"task_id": task_id, "task": req.task, "priority": req.priority},
    )
    await emit_log(db, entry)
    return JSONResponse(status_code=202, content={"task_id": task_id, "status": "queued", "task": req.task})
