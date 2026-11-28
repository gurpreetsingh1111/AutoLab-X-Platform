"""
AutoLab-X :: SQLAlchemy Async ORM Models
Full relational schema: research goals, hypotheses, experiments, steps,
results, agent instances, execution logs, PPO checkpoints, system events.
"""

from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


# ── Enums ──────────────────────────────────────────────────────────────────────
class ExperimentStatus(str, enum.Enum):
    PENDING = "pending"
    PLANNING = "planning"
    EXECUTING = "executing"
    ANALYZING = "analyzing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    HEALING = "healing"


class HypothesisStatus(str, enum.Enum):
    GENERATED = "generated"
    APPROVED = "approved"
    REJECTED = "rejected"
    TESTING = "testing"
    VALIDATED = "validated"
    INVALIDATED = "invalidated"


class AgentRole(str, enum.Enum):
    SCIENTIST = "scientist"
    PLANNER = "planner"
    EXECUTOR = "executor"
    CRITIC = "critic"
    MEMORY = "memory"
    EVOLUTION = "evolution"


class AgentStatus(str, enum.Enum):
    IDLE = "idle"
    ACTIVE = "active"
    ERROR = "error"
    HEALING = "healing"
    OFFLINE = "offline"


class DomainType(str, enum.Enum):
    ORGANIC_SYNTHESIS = "organic_synthesis"
    MATERIAL_SCIENCE = "material_science"
    DRUG_DISCOVERY = "drug_discovery"
    CLIMATE_CHEMISTRY = "climate_chemistry"
    SEMICONDUCTOR = "semiconductor"
    BIOTECHNOLOGY = "biotechnology"
    GENERAL = "general"


# ── Research Goal ──────────────────────────────────────────────────────────────
class ResearchGoal(TimestampMixin, Base):
    __tablename__ = "research_goals"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    domain: Mapped[DomainType] = mapped_column(SAEnum(DomainType), nullable=False, default=DomainType.GENERAL)
    priority: Mapped[int] = mapped_column(Integer, default=5)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    metadata_: Mapped[Dict[str, Any]] = mapped_column("metadata", JSON, default=dict)

    hypotheses: Mapped[List["Hypothesis"]] = relationship(
        "Hypothesis", back_populates="research_goal", cascade="all, delete-orphan"
    )
    experiments: Mapped[List["Experiment"]] = relationship("Experiment", back_populates="research_goal")

    def __repr__(self) -> str:
        return f"<ResearchGoal id={self.id} title={self.title!r}>"


# ── Hypothesis ─────────────────────────────────────────────────────────────────
class Hypothesis(TimestampMixin, Base):
    __tablename__ = "hypotheses"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    research_goal_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("research_goals.id"), nullable=False)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.5)
    novelty_score: Mapped[float] = mapped_column(Float, default=0.5)
    feasibility_score: Mapped[float] = mapped_column(Float, default=0.5)
    status: Mapped[HypothesisStatus] = mapped_column(SAEnum(HypothesisStatus), default=HypothesisStatus.GENERATED)
    embedding_vector: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    references: Mapped[List[str]] = mapped_column(JSON, default=list)
    scientist_agent_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agent_instances.id"), nullable=True
    )

    research_goal: Mapped["ResearchGoal"] = relationship("ResearchGoal", back_populates="hypotheses")
    experiments: Mapped[List["Experiment"]] = relationship("Experiment", back_populates="hypothesis")

    __table_args__ = (
        Index("idx_hypothesis_goal_status", "research_goal_id", "status"),
        Index("idx_hypothesis_novelty", "novelty_score"),
    )

    def __repr__(self) -> str:
        return f"<Hypothesis id={self.id} confidence={self.confidence_score:.2f}>"


# ── Experiment ─────────────────────────────────────────────────────────────────
class Experiment(TimestampMixin, Base):
    __tablename__ = "experiments"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    research_goal_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("research_goals.id"), nullable=False)
    hypothesis_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("hypotheses.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[ExperimentStatus] = mapped_column(SAEnum(ExperimentStatus), default=ExperimentStatus.PENDING)
    protocol: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    parameters: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    iteration: Mapped[int] = mapped_column(Integer, default=1)

    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    reward_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    success_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    novelty_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    efficiency_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    failure_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)

    research_goal: Mapped["ResearchGoal"] = relationship("ResearchGoal", back_populates="experiments")
    hypothesis: Mapped["Hypothesis"] = relationship("Hypothesis", back_populates="experiments")
    steps: Mapped[List["ExperimentStep"]] = relationship(
        "ExperimentStep", back_populates="experiment", cascade="all, delete-orphan",
        order_by="ExperimentStep.step_number",
    )
    result: Mapped[Optional["ExperimentResult"]] = relationship(
        "ExperimentResult", back_populates="experiment", uselist=False, cascade="all, delete-orphan"
    )
    agent_logs: Mapped[List["AgentExecutionLog"]] = relationship(
        "AgentExecutionLog", back_populates="experiment", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_experiment_status", "status"),
        Index("idx_experiment_goal", "research_goal_id"),
        Index("idx_experiment_created", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<Experiment id={self.id} status={self.status.value}>"


# ── Experiment Step ────────────────────────────────────────────────────────────
class ExperimentStep(TimestampMixin, Base):
    __tablename__ = "experiment_steps"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    experiment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("experiments.id"), nullable=False)
    step_number: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    expected_output: Mapped[str] = mapped_column(Text, nullable=False)
    actual_output: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="pending")
    duration_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    experiment: Mapped["Experiment"] = relationship("Experiment", back_populates="steps")

    __table_args__ = (UniqueConstraint("experiment_id", "step_number", name="uq_experiment_step"),)


# ── Experiment Result ──────────────────────────────────────────────────────────
class ExperimentResult(TimestampMixin, Base):
    __tablename__ = "experiment_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    experiment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiments.id"), nullable=False, unique=True
    )
    raw_data: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    processed_metrics: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    statistical_summary: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    hypothesis_supported: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    confidence_interval: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    anomalies_detected: Mapped[bool] = mapped_column(Boolean, default=False)
    anomaly_details: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    critic_feedback: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    critic_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    kg_node_ids: Mapped[List[str]] = mapped_column(JSON, default=list)

    experiment: Mapped["Experiment"] = relationship("Experiment", back_populates="result")

    def __repr__(self) -> str:
        return f"<ExperimentResult exp={self.experiment_id} supported={self.hypothesis_supported}>"


# ── Agent Instance ─────────────────────────────────────────────────────────────
class AgentInstance(TimestampMixin, Base):
    __tablename__ = "agent_instances"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    role: Mapped[AgentRole] = mapped_column(SAEnum(AgentRole), nullable=False)
    status: Mapped[AgentStatus] = mapped_column(SAEnum(AgentStatus), default=AgentStatus.IDLE)
    version: Mapped[str] = mapped_column(String(32), default="1.0.0")
    capabilities: Mapped[List[str]] = mapped_column(JSON, default=list)
    config: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    total_executions: Mapped[int] = mapped_column(Integer, default=0)
    successful_executions: Mapped[int] = mapped_column(Integer, default=0)
    failed_executions: Mapped[int] = mapped_column(Integer, default=0)
    avg_execution_time_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    last_heartbeat: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    execution_logs: Mapped[List["AgentExecutionLog"]] = relationship("AgentExecutionLog", back_populates="agent")

    __table_args__ = (Index("idx_agent_role_status", "role", "status"),)

    @property
    def success_rate(self) -> float:
        if self.total_executions == 0:
            return 0.0
        return self.successful_executions / self.total_executions


# ── Agent Execution Log ────────────────────────────────────────────────────────
class AgentExecutionLog(TimestampMixin, Base):
    __tablename__ = "agent_execution_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("agent_instances.id"), nullable=False)
    experiment_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experiments.id"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(256), nullable=False)
    input_data: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    output_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, nullable=False)
    duration_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    token_usage: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)

    agent: Mapped["AgentInstance"] = relationship("AgentInstance", back_populates="execution_logs")
    experiment: Mapped[Optional["Experiment"]] = relationship("Experiment", back_populates="agent_logs")

    __table_args__ = (
        Index("idx_agent_log_agent_id", "agent_id"),
        Index("idx_agent_log_experiment_id", "experiment_id"),
        Index("idx_agent_log_created", "created_at"),
    )


# ── PPO Checkpoint ─────────────────────────────────────────────────────────────
class PPOCheckpoint(TimestampMixin, Base):
    __tablename__ = "ppo_checkpoints"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    checkpoint_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    timestep: Mapped[int] = mapped_column(Integer, nullable=False)
    mean_reward: Mapped[float] = mapped_column(Float, nullable=False)
    std_reward: Mapped[float] = mapped_column(Float, nullable=False)
    episode_count: Mapped[int] = mapped_column(Integer, nullable=False)
    hyperparameters: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    metrics: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    is_best: Mapped[bool] = mapped_column(Boolean, default=False)

    __table_args__ = (
        Index("idx_ppo_timestep", "timestep"),
        Index("idx_ppo_is_best", "is_best"),
    )


# ── System Event ───────────────────────────────────────────────────────────────
class SystemEvent(TimestampMixin, Base):
    __tablename__ = "system_events"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_type: Mapped[str] = mapped_column(String(128), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), default="info")
    source: Mapped[str] = mapped_column(String(128), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("idx_event_type_severity", "event_type", "severity"),
        Index("idx_event_resolved", "resolved"),
    )