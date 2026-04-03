from collections.abc import AsyncGenerator

import psycopg2
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from config import settings
from db.models import Base

_base = settings.DATABASE_URL
TEST_DATABASE_URL = (_base if _base.endswith("/observability_test")
                     else _base.rsplit("/", 1)[0] + "/observability_test")

# Sync URL for psycopg2 truncation
TEST_DATABASE_URL_SYNC = settings.DATABASE_URL_SYNC.replace(
    "/observability", "/observability_test"
).replace("/observability_testtest", "/observability_test")


@pytest_asyncio.fixture(scope="session")
async def engine():
    eng = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture(scope="session")
async def session_factory(engine):
    return async_sessionmaker(engine, expire_on_commit=False)


@pytest.fixture(autouse=True)
def clean_tables():
    """Synchronous truncation to avoid event loop scope issues."""
    conn = psycopg2.connect(TEST_DATABASE_URL_SYNC)
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("TRUNCATE logs, metrics, alerts, agent_activity RESTART IDENTITY CASCADE")
    cur.close()
    conn.close()


@pytest.fixture(autouse=True)
def disable_chaos():
    """Disable chaos engine for all tests by default."""
    from mock_app.chaos import get_chaos_state
    state = get_chaos_state()
    original_enabled = state.enabled
    state.enabled = False
    yield
    state.enabled = original_enabled


@pytest_asyncio.fixture
async def db_session(session_factory) -> AsyncGenerator[AsyncSession, None]:
    """Function-scoped: each test gets a fresh session to avoid stale transaction state."""
    async with session_factory() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture(scope="session")
async def client(session_factory) -> AsyncGenerator[AsyncClient, None]:
    from mock_app.main import app
    from db.connection import get_db

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
