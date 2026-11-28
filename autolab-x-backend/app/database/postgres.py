"""
AutoLab-X :: PostgreSQL Async Database Layer
Connection pool, session lifecycle, health-check, and raw-query helpers.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool, QueuePool

from app.core.logging import get_logger
from app.core.settings import settings
from app.database.models import Base

log = get_logger(__name__)

_engine: Optional[AsyncEngine] = None
_session_factory: Optional[async_sessionmaker[AsyncSession]] = None


def _build_engine(testing: bool = False) -> AsyncEngine:
    """Build the SQLAlchemy async engine. NullPool in testing avoids connection leaks."""
    pool_class = NullPool if testing else QueuePool

    return create_async_engine(
        settings.postgres_dsn,
        poolclass=pool_class,
        pool_size=settings.POSTGRES_POOL_SIZE if not testing else None,
        max_overflow=settings.POSTGRES_MAX_OVERFLOW if not testing else None,
        pool_timeout=settings.POSTGRES_POOL_TIMEOUT if not testing else None,
        pool_pre_ping=True,
        pool_recycle=3600,
        echo=settings.DEBUG,
        future=True,
        connect_args={
            "server_settings": {
                "application_name": settings.APP_NAME,
                "statement_timeout": "120000",
                "lock_timeout": "30000",
            }
        },
    )


async def init_db(testing: bool = False) -> None:
    """Initialise the database engine and create tables. Call once at startup."""
    global _engine, _session_factory

    _engine = _build_engine(testing=testing)
    _session_factory = async_sessionmaker(
        bind=_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )

    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    log.info("postgresql.init", host=settings.POSTGRES_HOST, db=settings.POSTGRES_DB)


async def close_db() -> None:
    """Dispose the connection pool gracefully."""
    global _engine
    if _engine:
        await _engine.dispose()
        log.info("postgresql.closed")
        _engine = None


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Async context manager yielding a transactional session.

    Usage::
        async with get_session() as session:
            result = await session.execute(...)
    """
    if _session_factory is None:
        raise RuntimeError("Database not initialised — call init_db() first.")

    async with _session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency yielding a session per request.

    Usage::
        async def route(db: AsyncSession = Depends(get_db_session)): ...
    """
    async with get_session() as session:
        yield session


async def check_db_health() -> dict:
    """Lightweight connectivity check used by the /health endpoint."""
    try:
        async with get_session() as session:
            result = await session.execute(text("SELECT version() AS pg_version"))
            row = result.mappings().first()
            return {
                "status": "healthy",
                "pg_version": row["pg_version"].split(" ")[0] if row else "unknown",
            }
    except Exception as exc:
        log.error("postgresql.health_check.failed", error=str(exc))
        return {"status": "unhealthy", "error": str(exc)}


async def execute_raw(query: str, params: Optional[dict] = None) -> list[dict]:
    """Helper for one-off raw SQL queries (admin / debug use only)."""
    async with get_session() as session:
        result = await session.execute(text(query), params or {})
        return [dict(row) for row in result.mappings()]