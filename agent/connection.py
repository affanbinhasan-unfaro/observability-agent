"""
PostgreSQL connection pool for the agent (synchronous psycopg2).
Parses DATABASE_URL from the shared .env — strips the async driver
prefix (+asyncpg / +psycopg2) so psycopg2 can use the URL directly.
"""

from contextlib import contextmanager

import psycopg2
from psycopg2 import extras, pool

from . import config

_pool: pool.ThreadedConnectionPool | None = None


def _sync_dsn() -> str:
    """Return a plain postgresql:// DSN compatible with psycopg2."""
    return (
        config.DATABASE_URL
        .replace("postgresql+asyncpg://", "postgresql://")
        .replace("postgresql+psycopg2://", "postgresql://")
    )


def init_pool(minconn: int = 2, maxconn: int = 10) -> None:
    """Initialise the connection pool. Call once at agent startup."""
    global _pool
    if _pool is None:
        _pool = pool.ThreadedConnectionPool(minconn, maxconn, dsn=_sync_dsn())


def close_pool() -> None:
    """Shut down all connections. Call at agent shutdown."""
    global _pool
    if _pool:
        _pool.closeall()
        _pool = None


@contextmanager
def get_conn():
    """
    Yield a connection from the pool.
    Auto-commits on success, rolls back on exception, always returns
    the connection to the pool.
    """
    if _pool is None:
        raise RuntimeError("Connection pool not initialised — call init_pool() first")
    conn = _pool.getconn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        _pool.putconn(conn)


@contextmanager
def get_cursor(cursor_factory=None):
    """Convenience: yields a RealDictCursor (or custom factory)."""
    with get_conn() as conn:
        factory = cursor_factory or extras.RealDictCursor
        cur = conn.cursor(cursor_factory=factory)
        try:
            yield cur
        finally:
            cur.close()
