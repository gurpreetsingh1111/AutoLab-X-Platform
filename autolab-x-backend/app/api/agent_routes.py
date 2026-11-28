"""
AutoLab-X :: Agent API Routes
Fleet status, execution logs, and self-healing health endpoints.
"""

from __future__ import annotations

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.core.resilience import CircuitBreakerRegistry
from app.database.models import AgentExecutionLog, AgentInstance, AgentStatus
from app.database.postgres import get_db_session
from app.schemas.agent import (
    AgentExecutionLogResponse,
    AgentResponse,
    AgentStatusSummary,
)
from app.services.self_healing_service import self_healing_service

log = get_logger(__name__)

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("/status", response_model=AgentStatusSummary, summary="Fleet-wide agent status dashboard")
async def get_agent_status(db: AsyncSession = Depends(get_db_session)):
    result = await db.execute(select(AgentInstance).where(AgentInstance.is_active == True))  # noqa: E712
    agents = result.scalars().all()

    responses = [
        AgentResponse(
            id=a.id,
            name=a.name,
            role=a.role,
            status=a.status,
            version=a.version,
            capabilities=a.capabilities,
            total_executions=a.total_executions,
            successful_executions=a.successful_executions,
            failed_executions=a.failed_executions,
            success_rate=a.success_rate,
            avg_execution_time_ms=a.avg_execution_time_ms,
            last_heartbeat=a.last_heartbeat,
            is_active=a.is_active,
        )
        for a in agents
    ]

    return AgentStatusSummary(
        total_agents=len(responses),
        active_agents=sum(1 for a in responses if a.status == AgentStatus.ACTIVE),
        error_agents=sum(1 for a in responses if a.status == AgentStatus.ERROR),
        healing_agents=sum(1 for a in responses if a.status == AgentStatus.HEALING),
        agents=responses,
        circuit_breaker_states=CircuitBreakerRegistry.all_states(),
    )


@router.get("/{agent_id}/logs", response_model=List[AgentExecutionLogResponse], summary="Agent execution history")
async def get_agent_logs(
    agent_id: UUID,
    limit: int = Query(default=50, ge=1, le=500),
    db: AsyncSession = Depends(get_db_session),
):
    result = await db.execute(
        select(AgentExecutionLog)
        .where(AgentExecutionLog.agent_id == agent_id)
        .order_by(AgentExecutionLog.created_at.desc())
        .limit(limit)
    )
    logs = result.scalars().all()
    if not logs:
        # Confirm the agent itself exists, for a clearer 404 vs "just no logs yet"
        agent = await db.get(AgentInstance, agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail={"error_code": "AGENT_NOT_FOUND"})
    return [AgentExecutionLogResponse.model_validate(l) for l in logs]


@router.get("/health", summary="Self-healing system health summary")
async def get_health_summary():
    return await self_healing_service.get_health_summary()


@router.post("/health/scan", summary="Trigger an immediate agent health scan")
async def trigger_health_scan():
    issues = await self_healing_service.check_agent_health()
    return {"issues_found": len(issues), "issues": issues}