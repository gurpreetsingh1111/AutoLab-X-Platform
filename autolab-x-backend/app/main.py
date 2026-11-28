"""
AutoLab-X :: Application Entrypoint
FastAPI app wiring: lifecycle (DB/Neo4j/LLM init+teardown), middleware,
global exception handling, routers, and health/readiness endpoints.

Run with:
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
"""

from __future__ import annotations

import time
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.agent_routes import router as agent_router
from app.api.chat_routes import router as chat_router
from app.api.experiment_routes import router as experiment_router
from app.core.exceptions import AutoLabException
from app.core.logging import configure_logging, get_logger, set_request_id
from app.core.settings import settings
from app.database.neo4j import check_neo4j_health, close_neo4j, init_neo4j
from app.database.postgres import check_db_health, close_db, init_db
from app.services.knowledge_graph_service import create_schema_constraints
from app.services.llm_service import llm_service

configure_logging()
log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application startup/shutdown lifecycle — initialise and tear down all resources."""
    log.info("autolab_x.startup.begin", version=settings.APP_VERSION, env=settings.AUTOLAB_ENV.value)

    await init_db()
    await init_neo4j()
    await create_schema_constraints()

    log.info("autolab_x.startup.complete")
    yield

    log.info("autolab_x.shutdown.begin")
    await llm_service.aclose()
    await close_neo4j()
    await close_db()
    log.info("autolab_x.shutdown.complete")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "AutoLab-X: A Self-Evolving Multi-Agent Autonomous Robot Scientist "
        "for Closed-Loop Scientific Discovery. Multi-agent AI (Scientist, "
        "Planner, Executor, Critic, Memory, Evolution) orchestrated over a "
        "knowledge graph, with PPO-driven self-evolution and self-healing "
        "infrastructure."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request-scoped logging context + timing ────────────────────────────────────
@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
    rid = set_request_id(request.headers.get("x-request-id", ""))
    start = time.perf_counter()

    log.info("http.request.start", method=request.method, path=request.url.path, request_id=rid)
    response: Response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000

    response.headers["x-request-id"] = rid
    log.info(
        "http.request.complete",
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        duration_ms=round(duration_ms, 1),
        request_id=rid,
    )
    return response


# ── Global exception handlers ───────────────────────────────────────────────────
@app.exception_handler(AutoLabException)
async def autolab_exception_handler(request: Request, exc: AutoLabException) -> JSONResponse:
    log.error("http.error.autolab_exception", error_code=exc.error_code, message=exc.message, path=request.url.path)
    return JSONResponse(status_code=exc.status_code, content=exc.to_dict())


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "error_code": "VALIDATION_ERROR",
            "message": "Request validation failed",
            "details": {"errors": exc.errors()},
        },
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    detail = exc.detail if isinstance(exc.detail, dict) else {"message": str(exc.detail)}
    return JSONResponse(status_code=exc.status_code, content={"error_code": "HTTP_ERROR", **detail})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    log.error("http.error.unhandled", error=str(exc), path=request.url.path, exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error_code": "INTERNAL_SERVER_ERROR", "message": "An unexpected error occurred."},
    )


# ── Health / readiness ──────────────────────────────────────────────────────────
@app.get("/health", tags=["system"], summary="Liveness probe")
async def health() -> dict:
    return {"status": "ok", "service": settings.APP_NAME, "version": settings.APP_VERSION}


@app.get("/health/ready", tags=["system"], summary="Readiness probe — checks all dependencies")
async def readiness() -> dict:
    pg_health = await check_db_health()
    neo4j_health = await check_neo4j_health()
    all_healthy = pg_health["status"] == "healthy" and neo4j_health["status"] == "healthy"
    return {
        "status": "ready" if all_healthy else "degraded",
        "dependencies": {"postgresql": pg_health, "neo4j": neo4j_health},
    }


@app.get("/", tags=["system"], summary="Service info")
async def root() -> dict:
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "description": "Self-Evolving Multi-Agent Autonomous Robot Scientist",
        "docs": "/docs",
        "agents": ["scientist", "planner", "executor", "critic", "memory", "evolution"],
    }


# ── Routers ──────────────────────────────────────────────────────────────────────
app.include_router(experiment_router, prefix=settings.API_V1_PREFIX)
app.include_router(agent_router, prefix=settings.API_V1_PREFIX)
app.include_router(chat_router, prefix=settings.API_V1_PREFIX)