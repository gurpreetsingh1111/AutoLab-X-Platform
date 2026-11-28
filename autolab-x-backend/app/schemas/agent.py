"""
AutoLab-X :: Agent & Chat Pydantic Schemas
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.database.models import AgentRole, AgentStatus


class AgentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    role: AgentRole
    status: AgentStatus
    version: str
    capabilities: List[str]
    total_executions: int
    successful_executions: int
    failed_executions: int
    success_rate: float
    avg_execution_time_ms: Optional[float]
    last_heartbeat: Optional[datetime]
    is_active: bool


class AgentExecutionLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    agent_id: UUID
    experiment_id: Optional[UUID]
    action: str
    success: bool
    duration_ms: Optional[float]
    error_message: Optional[str]
    created_at: datetime


class AgentStatusSummary(BaseModel):
    """Aggregate fleet-wide status — powers the /agents/status dashboard endpoint."""

    total_agents: int
    active_agents: int
    error_agents: int
    healing_agents: int
    agents: List[AgentResponse]
    circuit_breaker_states: Dict[str, str] = Field(default_factory=dict)


class ChatMessageRole(BaseModel):
    role: str  # "user" | "assistant" | "system"
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=8000)
    conversation_id: Optional[UUID] = None
    experiment_id: Optional[UUID] = Field(
        default=None, description="If set, chat is scoped to this experiment's context."
    )
    history: List[ChatMessageRole] = Field(default_factory=list)


class ChatResponse(BaseModel):
    conversation_id: UUID
    reply: str
    intent: Optional[str] = None  # "query_status" | "approve_hypothesis" | "start_experiment" | "general"
    actions_taken: List[str] = Field(default_factory=list)
    suggested_followups: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)