import asyncio
import time
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession

from db.connection import close_db, get_db, init_db
from mock_app.chaos import ChaosMiddleware, get_chaos_state
from mock_app.routes import auth, health, orders, process, upload, users
from mock_app.scenarios import scenario_manager, scenario_tick_loop

_stats: dict[str, Any] = {"request_count": 0, "error_count": 0, "total_response_ms": 0.0}


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    tick_task = asyncio.create_task(scenario_tick_loop())
    yield
    tick_task.cancel()
    await close_db()


app = FastAPI(title="Mock Observability App", lifespan=lifespan)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
# Pure ASGI middleware — registered directly on the ASGI stack
app.add_middleware(ChaosMiddleware)

app.include_router(health.router)
app.include_router(users.router)
app.include_router(orders.router)
app.include_router(process.router)
app.include_router(upload.router)
app.include_router(auth.router)


@app.post("/admin/scenario/{name}")
async def trigger_scenario(name: str) -> dict:
    scenario_manager.start_scenario(name)
    return {"status": "started", "scenario": name}


@app.post("/admin/chaos")
async def toggle_chaos(enabled: bool) -> dict:
    get_chaos_state().enabled = enabled
    return {"chaos_enabled": enabled}


@app.get("/admin/stats")
async def get_stats(db: AsyncSession = Depends(get_db)) -> dict:
    from sqlalchemy import func, select, text
    from db.models import Log
    from datetime import datetime, timedelta, timezone

    cutoff = datetime.now(tz=timezone.utc) - timedelta(hours=1)
    result = await db.execute(
        select(
            func.count(Log.id).label("request_count"),
            func.avg(Log.response_time_ms).label("avg_response_ms"),
        ).where(Log.timestamp >= cutoff)
    )
    row = result.one()
    error_result = await db.execute(
        select(func.count(Log.id)).where(
            Log.timestamp >= cutoff,
            Log.status_code >= 500,
        )
    )
    error_count = error_result.scalar() or 0
    return {
        "request_count": row.request_count or 0,
        "error_count": error_count,
        "avg_response_ms": round(row.avg_response_ms or 0, 2),
        "current_scenario": scenario_manager.current_scenario,
    }
