import asyncio
import random

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from db.connection import get_db
from mock_app.log_emitter import create_log_entry, emit_log

router = APIRouter()


class UploadRequest(BaseModel):
    filename: str
    size_bytes: int = 1024


@router.post("/api/upload")
async def upload_file(req: UploadRequest, db: AsyncSession = Depends(get_db)) -> JSONResponse:
    await asyncio.sleep(random.uniform(0.05, 0.2))
    roll = random.random()

    if roll < 0.05:
        entry = create_log_entry(
            level="CRITICAL",
            service="upload-service",
            endpoint="/api/upload",
            status_code=500,
            response_time_ms=random.uniform(500, 2000),
            message=f"Storage backend unreachable, file lost: {req.filename}",
            metadata={"filename": req.filename, "error": "storage_unreachable"},
        )
        await emit_log(db, entry)
        return JSONResponse(status_code=500, content={"detail": "Storage backend unreachable"})

    if roll < 0.15:
        entry = create_log_entry(
            level="ERROR",
            service="upload-service",
            endpoint="/api/upload",
            status_code=500,
            response_time_ms=random.uniform(200, 800),
            message=f"Disk write failed for {req.filename}: insufficient space",
            metadata={"filename": req.filename, "error": "disk_full"},
        )
        await emit_log(db, entry)
        return JSONResponse(status_code=500, content={"detail": "Disk write failed"})

    if roll < 0.23:
        entry = create_log_entry(
            level="WARN",
            service="upload-service",
            endpoint="/api/upload",
            status_code=413,
            response_time_ms=random.uniform(20, 80),
            message=f"File too large: {req.filename} ({req.size_bytes} bytes)",
            metadata={"filename": req.filename, "size_bytes": req.size_bytes, "error": "file_too_large"},
        )
        await emit_log(db, entry)
        return JSONResponse(status_code=413, content={"detail": "File too large"})

    upload_id = random.randint(100000, 999999)
    entry = create_log_entry(
        level="INFO",
        service="upload-service",
        endpoint="/api/upload",
        status_code=201,
        response_time_ms=random.uniform(40, 200),
        message=f"File {req.filename} uploaded successfully",
        metadata={"upload_id": upload_id, "filename": req.filename, "size_bytes": req.size_bytes},
    )
    await emit_log(db, entry)
    return JSONResponse(
        status_code=201,
        content={"upload_id": upload_id, "filename": req.filename, "status": "uploaded"},
    )
