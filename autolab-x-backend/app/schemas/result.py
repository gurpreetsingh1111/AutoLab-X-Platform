"""
AutoLab-X :: Experiment Result Pydantic Schemas
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ConfidenceInterval(BaseModel):
    metric: str
    lower: float
    upper: float
    confidence_level: float = 0.95


class StatisticalSummary(BaseModel):
    mean: Optional[float] = None
    std: Optional[float] = None
    min: Optional[float] = None
    max: Optional[float] = None
    n_samples: Optional[int] = None
    p_value: Optional[float] = None


class AnomalyDetail(BaseModel):
    metric: str
    observed_value: float
    expected_range: tuple[float, float]
    z_score: float
    severity: str  # "low" | "medium" | "high" | "critical"


class ResultCreate(BaseModel):
    experiment_id: UUID
    raw_data: Dict[str, Any]
    processed_metrics: Dict[str, Any] = Field(default_factory=dict)
    statistical_summary: Optional[StatisticalSummary] = None
    hypothesis_supported: Optional[bool] = None
    confidence_interval: Optional[Dict[str, Any]] = None


class ResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    experiment_id: UUID
    raw_data: Dict[str, Any]
    processed_metrics: Dict[str, Any]
    statistical_summary: Dict[str, Any]
    hypothesis_supported: Optional[bool]
    confidence_interval: Optional[Dict[str, Any]]
    anomalies_detected: bool
    anomaly_details: Optional[Dict[str, Any]]
    critic_feedback: Optional[str]
    critic_score: Optional[float]
    kg_node_ids: List[str]
    created_at: datetime


class CriticEvaluation(BaseModel):
    """Structured output the Critic Agent must produce."""

    experiment_id: UUID
    hypothesis_supported: bool
    confidence: float = Field(ge=0.0, le=1.0)
    critic_score: float = Field(ge=0.0, le=10.0)
    reward_components: Dict[str, float] = Field(
        default_factory=dict,
        description="e.g. {'success_score': 8.5, 'novelty_score': 6.0, 'efficiency_score': 7.2}",
    )
    feedback: str
    anomalies: List[AnomalyDetail] = Field(default_factory=list)
    recommended_next_action: str  # "validate" | "retry" | "abandon" | "refine_hypothesis"