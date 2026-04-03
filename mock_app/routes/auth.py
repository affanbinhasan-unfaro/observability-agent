import asyncio
import random

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from db.connection import get_db
from mock_app.log_emitter import create_log_entry, emit_log

router = APIRouter()

VALID_USERS = {"admin": "password", "user": "secret"}


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/api/auth/login")
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)) -> JSONResponse:
    await asyncio.sleep(random.uniform(0.01, 0.08))
    roll = random.random()

    if roll < 0.04:
        entry = create_log_entry(
            level="CRITICAL",
            service="auth-service",
            endpoint="/api/auth/login",
            status_code=500,
            response_time_ms=random.uniform(200, 600),
            message=f"Auth service internal failure for {req.username}: token signing key unavailable",
            metadata={"username": req.username, "error": "signing_key_unavailable"},
        )
        await emit_log(db, entry)
        return JSONResponse(status_code=500, content={"detail": "Auth service internal failure"})

    if roll < 0.10:
        entry = create_log_entry(
            level="ERROR",
            service="auth-service",
            endpoint="/api/auth/login",
            status_code=500,
            response_time_ms=random.uniform(100, 300),
            message=f"Auth backend unreachable for {req.username}",
            metadata={"username": req.username, "error": "auth_backend_unreachable"},
        )
        await emit_log(db, entry)
        return JSONResponse(status_code=500, content={"detail": "Auth backend unreachable"})

    if roll < 0.16:
        entry = create_log_entry(
            level="WARN",
            service="auth-service",
            endpoint="/api/auth/login",
            status_code=403,
            response_time_ms=random.uniform(20, 80),
            message=f"Account locked for {req.username}: too many failed attempts",
            metadata={"username": req.username, "error": "account_locked"},
        )
        await emit_log(db, entry)
        return JSONResponse(status_code=403, content={"detail": "Account locked"})

    if req.username not in VALID_USERS or VALID_USERS[req.username] != req.password:
        entry = create_log_entry(
            level="WARN",
            service="auth-service",
            endpoint="/api/auth/login",
            status_code=401,
            response_time_ms=random.uniform(10, 50),
            message=f"Login failed for {req.username}: invalid credentials",
            metadata={"username": req.username},
        )
        await emit_log(db, entry)
        return JSONResponse(status_code=401, content={"detail": "Invalid credentials"})

    entry = create_log_entry(
        level="INFO",
        service="auth-service",
        endpoint="/api/auth/login",
        status_code=200,
        response_time_ms=random.uniform(10, 80),
        message=f"Login successful for {req.username}",
        metadata={"username": req.username},
    )
    await emit_log(db, entry)
    return JSONResponse(
        content={"token": f"mock-token-{random.randint(1000, 9999)}", "username": req.username}
    )
