import time
import uuid

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Log
from sqlalchemy import select


pytestmark = pytest.mark.asyncio


async def test_health_returns_200(client: AsyncClient):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


async def test_get_user_returns_user_or_404(client: AsyncClient):
    resp = await client.get("/api/users/1")
    assert resp.status_code in (200, 404)
    assert resp.headers["content-type"].startswith("application/json")


async def test_create_user_returns_201(client: AsyncClient):
    resp = await client.post("/api/users", json={"name": "Alice", "email": "alice@example.com"})
    assert resp.status_code == 201


async def test_get_orders_returns_list(client: AsyncClient):
    resp = await client.get("/api/orders")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


async def test_create_order_returns_201(client: AsyncClient):
    resp = await client.post(
        "/api/orders", json={"item": "widget", "quantity": 1, "price": 5.99}
    )
    assert resp.status_code == 201


async def test_process_endpoint_accepts_post(client: AsyncClient):
    resp = await client.post("/api/process", json={"task": "run-job", "priority": 1})
    assert resp.status_code in (200, 202)


async def test_upload_endpoint_accepts_post(client: AsyncClient):
    resp = await client.post("/api/upload", json={"filename": "test.csv", "size_bytes": 512})
    assert resp.status_code in (200, 201)


async def test_auth_login_with_valid_creds(client: AsyncClient):
    resp = await client.post(
        "/api/auth/login", json={"username": "admin", "password": "password"}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "token" in data


async def test_log_is_written_to_database(client: AsyncClient, db_session: AsyncSession):
    from sqlalchemy import func
    before = (await db_session.execute(select(func.count(Log.id)))).scalar()
    await client.get("/health")
    after = (await db_session.execute(select(func.count(Log.id)))).scalar()
    assert after > before


async def test_log_entry_has_correct_fields(client: AsyncClient, db_session: AsyncSession):
    resp = await client.get("/api/users/42")
    # Query latest log for this endpoint
    result = await db_session.execute(
        select(Log)
        .where(Log.endpoint.like("%/api/users%"))
        .order_by(Log.timestamp.desc())
        .limit(1)
    )
    log = result.scalar_one_or_none()
    assert log is not None
    assert log.service != ""
    assert log.level in ("INFO", "WARN", "ERROR", "CRITICAL")
    # Validate trace_id is UUID format
    uuid.UUID(log.trace_id)


async def test_chaos_middleware_can_inject_errors(client: AsyncClient):
    # Set 100% error rate
    await client.post("/admin/chaos", params={"enabled": "true"})
    from mock_app.chaos import get_chaos_state
    state = get_chaos_state()
    original_rate = state.error_rate
    state.error_rate = 1.0
    state.enabled = True

    error_seen = False
    for _ in range(10):
        resp = await client.get("/api/orders")
        if resp.status_code >= 500:
            error_seen = True
            break

    state.error_rate = original_rate
    assert error_seen, "Expected at least one 5xx with 100% error rate"


async def test_chaos_middleware_can_inject_delays(client: AsyncClient):
    from mock_app.chaos import get_chaos_state
    state = get_chaos_state()
    original_slow = state.slow_rate
    original_delay = state.max_delay_ms
    state.slow_rate = 1.0
    state.max_delay_ms = 600
    state.enabled = True

    start = time.monotonic()
    await client.get("/api/orders")
    elapsed_ms = (time.monotonic() - start) * 1000

    state.slow_rate = original_slow
    state.max_delay_ms = original_delay
    assert elapsed_ms >= 500, f"Expected delay >= 500ms but got {elapsed_ms:.0f}ms"


async def test_scenario_trigger_endpoint(client: AsyncClient):
    resp = await client.post("/admin/scenario/deployment_spike")
    assert resp.status_code == 200
    data = resp.json()
    assert data["scenario"] == "deployment_spike"
    # Clean up
    from mock_app.scenarios import scenario_manager
    scenario_manager.stop_scenario()


async def test_admin_stats_endpoint(client: AsyncClient):
    for _ in range(5):
        await client.get("/health")
    resp = await client.get("/admin/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "request_count" in data
    assert data["request_count"] >= 5


async def test_multiple_requests_generate_multiple_logs(
    client: AsyncClient, db_session: AsyncSession
):
    from sqlalchemy import func
    before = (await db_session.execute(select(func.count(Log.id)))).scalar()
    for _ in range(10):
        await client.get("/health")
    after = (await db_session.execute(select(func.count(Log.id)))).scalar()
    assert after - before >= 10
