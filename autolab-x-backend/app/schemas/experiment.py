"""
AutoLab-X :: Experiment Pydantic Schemas
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.database.models import DomainType, ExperimentStatus


class ExperimentStepSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    step_number: int
    name: str
    description: str
    expected_output: str
    actual_output: Optional[Dict[str, Any]] = None
    status: str = "pending"
    duration_ms: Optional[float] = None
    error_message: Optional[str] = None


class ExperimentCreate(BaseModel):
    research_goal_id: UUID
    hypothesis_id: UUID
    title: str = Field(..., min_length=5, max_length=512)
    description: str = Field(..., min_length=10)
    protocol: Dict[str, Any] = Field(default_factory=dict)
    parameters: Dict[str, Any] = Field(default_factory=dict)


class ExperimentStartRequest(BaseModel):
    """Top-level entry point: user provides a goal, the full pipeline runs."""

    goal_title: str = Field(..., min_length=5, max_length=512)
    goal_description: str = Field(..., min_length=10)
    domain: DomainType = DomainType.GENERAL
    priority: int = Field(default=5, ge=1, le=10)
    auto_approve_hypothesis: bool = Field(
        default=True, description="If False, pauses after hypothesis generation for human review."
    )
    max_iterations: int = Field(default=1, ge=1, le=20)


class ExperimentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    research_goal_id: UUID
    hypothesis_id: UUID
    title: str
    description: str
    status: ExperimentStatus
    protocol: Dict[str, Any]
    parameters: Dict[str, Any]
    iteration: int
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    reward_score: Optional[float] = None
    success_score: Optional[float] = None
    novelty_score: Optional[float] = None
    efficiency_score: Optional[float] = None
    failure_reason: Optional[str] = None
    retry_count: int
    created_at: datetime
    updated_at: datetime


class ExperimentDetailResponse(ExperimentResponse):
    steps: List[ExperimentStepSchema] = Field(default_factory=list)


class ExperimentListResponse(BaseModel):
    items: List[ExperimentResponse]
    total: int
    page: int
    page_size: int


class ExperimentPipelineStatus(BaseModel):
    """Real-time status of a running closed-loop pipeline (for polling/streaming)."""

    experiment_id: UUID
    current_stage: str  # scientist | planner | executor | critic | memory | evolution
    status: ExperimentStatus
    progress_pct: float = Field(ge=0.0, le=100.0)
    message: str
    updated_at: datetime