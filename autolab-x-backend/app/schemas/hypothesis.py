"""
AutoLab-X :: Hypothesis Pydantic Schemas
Request/response contracts for the API layer — decoupled from ORM models
so internal DB shape can evolve independently of the public API.
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.database.models import DomainType, HypothesisStatus


class HypothesisBase(BaseModel):
    statement: str = Field(..., min_length=10, max_length=2000)
    rationale: str = Field(..., min_length=10, max_length=4000)


class HypothesisCreate(HypothesisBase):
    research_goal_id: UUID
    confidence_score: float = Field(default=0.5, ge=0.0, le=1.0)
    novelty_score: float = Field(default=0.5, ge=0.0, le=1.0)
    feasibility_score: float = Field(default=0.5, ge=0.0, le=1.0)
    references: List[str] = Field(default_factory=list)


class HypothesisUpdate(BaseModel):
    status: Optional[HypothesisStatus] = None
    confidence_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    novelty_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    feasibility_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class HypothesisResponse(HypothesisBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    research_goal_id: UUID
    confidence_score: float
    novelty_score: float
    feasibility_score: float
    status: HypothesisStatus
    references: List[str]
    created_at: datetime
    updated_at: datetime

    @property
    def overall_score(self) -> float:
        """Weighted composite used for ranking which hypothesis to test next."""
        return round(
            0.4 * self.confidence_score + 0.35 * self.novelty_score + 0.25 * self.feasibility_score,
            4,
        )


class HypothesisGenerationRequest(BaseModel):
    """Payload sent to the Scientist Agent to generate new hypotheses."""

    research_goal_id: UUID
    domain: DomainType
    context: Optional[str] = Field(
        default=None, description="Extra context — prior findings, constraints, literature notes."
    )
    n_candidates: int = Field(default=3, ge=1, le=10)
    avoid_duplicate_of: List[str] = Field(
        default_factory=list, description="Statements to avoid re-proposing (novelty filter)."
    )

    @field_validator("context")
    @classmethod
    def strip_context(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() if v else v


class HypothesisGenerationResponse(BaseModel):
    research_goal_id: UUID
    candidates: List[HypothesisResponse]
    generation_metadata: dict = Field(default_factory=dict)