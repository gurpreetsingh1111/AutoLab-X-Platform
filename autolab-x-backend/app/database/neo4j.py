"""
AutoLab-X :: Neo4j Driver Bootstrap
Thin async driver lifecycle wrapper. The rich graph-domain operations
(hypothesis nodes, lineage tracking, similarity search, etc.) live in
app/services/knowledge_graph_service.py — this module owns only the
connection / session plumbing so it can be reused by other services.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

from neo4j import AsyncDriver, AsyncGraphDatabase, AsyncSession
from neo4j.exceptions import Neo4jError, ServiceUnavailable

from app.core.logging import get_logger
from app.core.settings import settings

log = get_logger(__name__)

_driver: Optional[AsyncDriver] = None


async def init_neo4j() -> None:
    """Create the global driver and verify connectivity. Call once at startup."""
    global _driver
    _driver = AsyncGraphDatabase.driver(
        settings.NEO4J_URI,
        auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
        max_connection_pool_size=settings.NEO4J_MAX_CONNECTION_POOL_SIZE,
        connection_timeout=settings.NEO4J_CONNECTION_TIMEOUT,
    )
    await _driver.verify_connectivity()
    log.info("neo4j.driver.init", uri=settings.NEO4J_URI, database=settings.NEO4J_DATABASE)


async def close_neo4j() -> None:
    """Close the global driver gracefully."""
    global _driver
    if _driver:
        await _driver.close()
        log.info("neo4j.driver.closed")
        _driver = None


def get_driver() -> AsyncDriver:
    if _driver is None:
        raise RuntimeError("Neo4j driver not initialised — call init_neo4j() first.")
    return _driver


@asynccontextmanager
async def get_neo4j_session() -> AsyncGenerator[AsyncSession, None]:
    """Async context manager yielding a Neo4j session bound to the configured database."""
    driver = get_driver()
    async with driver.session(database=settings.NEO4J_DATABASE) as session:
        yield session


async def check_neo4j_health() -> dict:
    """Lightweight connectivity check used by the /health endpoint."""
    try:
        async with get_neo4j_session() as session:
            result = await session.run(
                "CALL dbms.components() YIELD name, versions RETURN name, versions LIMIT 1"
            )
            record = await result.single()
            return {
                "status": "healthy",
                "neo4j_version": record["versions"][0] if record else "unknown",
            }
    except (Neo4jError, ServiceUnavailable) as exc:
        log.error("neo4j.health_check.failed", error=str(exc))
        return {"status": "unhealthy", "error": str(exc)}