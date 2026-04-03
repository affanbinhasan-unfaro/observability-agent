import asyncio
import random

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from db.connection import get_db
from mock_app.log_emitter import create_log_entry, emit_log

router = APIRouter()


class UserCreate(BaseModel):
    name: str
    email: str


@router.get("/api/users/{user_id}")
async def get_user(user_id: int, db: AsyncSession = Depends(get_db)) -> JSONResponse:
    await asyncio.sleep(random.uniform(0.01, 0.1))
    roll = random.random()

    if roll < 0.03:
        entry = create_log_entry(
            level="CRITICAL",
            service="user-service",
            endpoint=f"/api/users/{user_id}",
            status_code=500,
            response_time_ms=random.uniform(200, 500),
            message="Database connection lost while fetching user",
            metadata={"user_id": user_id, "error": "connection_lost"},
        )
        await emit_log(db, entry)
        return JSONResponse(status_code=500, content={"detail": "Database connection lost"})

    if roll < 0.13:
        entry = create_log_entry(
            level="ERROR",
            service="user-service",
            endpoint=f"/api/users/{user_id}",
            status_code=500,
            response_time_ms=random.uniform(100, 400),
            message=f"DB query timeout fetching user {user_id}",
            metadata={"user_id": user_id, "error": "query_timeout"},
        )
        await emit_log(db, entry)
        return JSONResponse(status_code=500, content={"detail": "Query timeout"})

    if roll < 0.20:
        entry = create_log_entry(
            level="WARN",
            service="user-service",
            endpoint=f"/api/users/{user_id}",
            status_code=404,
            response_time_ms=random.uniform(10, 80),
            message=f"User {user_id} not found",
            metadata={"user_id": user_id},
        )
        await emit_log(db, entry)
        return JSONResponse(status_code=404, content={"detail": f"User {user_id} not found"})

    entry = create_log_entry(
        level="INFO",
        service="user-service",
        endpoint=f"/api/users/{user_id}",
        status_code=200,
        response_time_ms=random.uniform(10, 100),
        message=f"User {user_id} retrieved successfully",
        metadata={"user_id": user_id},
    )
    await emit_log(db, entry)
    return JSONResponse(content={"id": user_id, "name": f"User {user_id}", "email": f"user{user_id}@example.com"})


@router.post("/api/users", status_code=201)
async def create_user(user: UserCreate, db: AsyncSession = Depends(get_db)) -> JSONResponse:
    await asyncio.sleep(random.uniform(0.01, 0.1))
    roll = random.random()

    if roll < 0.08:
        entry = create_log_entry(
            level="ERROR",
            service="user-service",
            endpoint="/api/users",
            status_code=500,
            response_time_ms=random.uniform(50, 200),
            message=f"Failed to create user {user.email}: duplicate key violation",
            metadata={"email": user.email, "error": "duplicate_key"},
        )
        await emit_log(db, entry)
        return JSONResponse(status_code=500, content={"detail": "Duplicate key violation"})

    new_id = random.randint(1, 10000)
    entry = create_log_entry(
        level="INFO",
        service="user-service",
        endpoint="/api/users",
        status_code=201,
        response_time_ms=random.uniform(20, 120),
        message=f"User created: {user.email}",
        metadata={"email": user.email, "user_id": new_id},
    )
    await emit_log(db, entry)
    return JSONResponse(status_code=201, content={"id": new_id, "name": user.name, "email": user.email})
