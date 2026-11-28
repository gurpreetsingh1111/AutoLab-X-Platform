"""
AutoLab-X :: Exception Hierarchy
Domain-specific exceptions so callers can catch precisely and the API layer
can map errors to correct HTTP status codes.
"""

from __future__ import annotations

from typing import Any, Dict, Optional


class AutoLabException(Exception):
    """Base exception for every AutoLab-X domain error."""

    status_code: int = 500
    error_code: str = "AUTOLAB_INTERNAL_ERROR"

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        self.message = message
        self.details = details or {}
        super().__init__(message)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "error_code": self.error_code,
            "message": self.message,
            "details": self.details,
        }


# ── Agent errors ────────────────────────────────────────────────────────────────
class AgentException(AutoLabException):
    status_code = 500
    error_code = "AGENT_ERROR"


class AgentExecutionError(AgentException):
    error_code = "AGENT_EXECUTION_FAILED"


class AgentTimeoutError(AgentException):
    status_code = 504
    error_code = "AGENT_TIMEOUT"


class AgentValidationError(AgentException):
    status_code = 422
    error_code = "AGENT_OUTPUT_INVALID"


class MaxRetriesExceededError(AgentException):
    status_code = 503
    error_code = "MAX_RETRIES_EXCEEDED"


# ── LLM errors ──────────────────────────────────────────────────────────────────
class LLMException(AutoLabException):
    status_code = 502
    error_code = "LLM_ERROR"


class LLMRateLimitError(LLMException):
    status_code = 429
    error_code = "LLM_RATE_LIMITED"


class LLMParsingError(LLMException):
    status_code = 422
    error_code = "LLM_OUTPUT_UNPARSEABLE"


# ── Experiment errors ─────────────────────────────────────────────────────────
class ExperimentException(AutoLabException):
    status_code = 400
    error_code = "EXPERIMENT_ERROR"


class ExperimentNotFoundError(ExperimentException):
    status_code = 404
    error_code = "EXPERIMENT_NOT_FOUND"


class InvalidExperimentStateError(ExperimentException):
    status_code = 409
    error_code = "INVALID_EXPERIMENT_STATE"


class ExperimentExecutionFailedError(ExperimentException):
    status_code = 500
    error_code = "EXPERIMENT_EXECUTION_FAILED"


# ── Hypothesis errors ──────────────────────────────────────────────────────────
class HypothesisException(AutoLabException):
    status_code = 400
    error_code = "HYPOTHESIS_ERROR"


class HypothesisNotFoundError(HypothesisException):
    status_code = 404
    error_code = "HYPOTHESIS_NOT_FOUND"


# ── Knowledge Graph errors ──────────────────────────────────────────────────────
class KnowledgeGraphException(AutoLabException):
    status_code = 502
    error_code = "KNOWLEDGE_GRAPH_ERROR"


class KGConnectionError(KnowledgeGraphException):
    status_code = 503
    error_code = "KG_CONNECTION_FAILED"


class KGNodeNotFoundError(KnowledgeGraphException):
    status_code = 404
    error_code = "KG_NODE_NOT_FOUND"


# ── Database errors ──────────────────────────────────────────────────────────────
class DatabaseException(AutoLabException):
    status_code = 503
    error_code = "DATABASE_ERROR"


class DatabaseConnectionError(DatabaseException):
    error_code = "DATABASE_CONNECTION_FAILED"


class RecordNotFoundError(DatabaseException):
    status_code = 404
    error_code = "RECORD_NOT_FOUND"


# ── PPO / RL errors ──────────────────────────────────────────────────────────────
class PPOException(AutoLabException):
    status_code = 500
    error_code = "PPO_ERROR"


class PPOCheckpointError(PPOException):
    error_code = "PPO_CHECKPOINT_FAILED"


class PPOTrainingError(PPOException):
    error_code = "PPO_TRAINING_FAILED"


# ── Self-healing errors ──────────────────────────────────────────────────────────
class SelfHealingException(AutoLabException):
    status_code = 500
    error_code = "SELF_HEALING_ERROR"


class CircuitBreakerOpenError(SelfHealingException):
    status_code = 503
    error_code = "CIRCUIT_BREAKER_OPEN"


class UnrecoverableAnomalyError(SelfHealingException):
    error_code = "UNRECOVERABLE_ANOMALY"


# ── Validation errors ──────────────────────────────────────────────────────────
class ValidationException(AutoLabException):
    status_code = 422
    error_code = "VALIDATION_ERROR"