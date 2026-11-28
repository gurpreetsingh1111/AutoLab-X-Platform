"""
AutoLab-X :: Logging Infrastructure
Structured JSON logging for production; pretty console logs for local dev.
Context-aware: every log line auto-carries request_id / experiment_id / agent_id.
"""

from __future__ import annotations

import logging
import sys
from contextvars import ContextVar
from typing import Any, Dict
from uuid import uuid4

import structlog

from app.core.settings import Environment, settings

# ── Context variables (propagate across async tasks automatically) ────────────
_request_id_var: ContextVar[str] = ContextVar("request_id", default="")
_experiment_id_var: ContextVar[str] = ContextVar("experiment_id", default="")
_agent_id_var: ContextVar[str] = ContextVar("agent_id", default="")


def set_request_id(value: str = "") -> str:
    rid = value or str(uuid4())
    _request_id_var.set(rid)
    return rid


def get_request_id() -> str:
    return _request_id_var.get()


def set_experiment_context(experiment_id: str) -> None:
    _experiment_id_var.set(experiment_id)


def clear_experiment_context() -> None:
    _experiment_id_var.set("")


def set_agent_context(agent_id: str) -> None:
    _agent_id_var.set(agent_id)


def clear_agent_context() -> None:
    _agent_id_var.set("")


# ── Custom processors ──────────────────────────────────────────────────────────
def _add_autolab_context(logger: Any, method: str, event_dict: Dict[str, Any]) -> Dict[str, Any]:
    """Inject AutoLab-X contextual metadata into every log record."""
    event_dict["service"] = settings.APP_NAME
    event_dict["version"] = settings.APP_VERSION
    event_dict["env"] = settings.AUTOLAB_ENV.value

    rid = _request_id_var.get()
    if rid:
        event_dict["request_id"] = rid

    exp_id = _experiment_id_var.get()
    if exp_id:
        event_dict["experiment_id"] = exp_id

    agent_id = _agent_id_var.get()
    if agent_id:
        event_dict["agent_id"] = agent_id

    return event_dict


def _censor_sensitive_keys(logger: Any, method: str, event_dict: Dict[str, Any]) -> Dict[str, Any]:
    """Redact API keys / passwords / tokens that leak into logs."""
    sensitive = {"password", "api_key", "secret", "token", "authorization"}
    for key in list(event_dict.keys()):
        if any(s in key.lower() for s in sensitive):
            event_dict[key] = "***REDACTED***"
    return event_dict


# ── Setup ──────────────────────────────────────────────────────────────────────
def configure_logging() -> None:
    """One-time logging configuration. Call exactly once at app startup."""
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        _add_autolab_context,
        _censor_sensitive_keys,
        structlog.processors.StackInfoRenderer(),
    ]

    if settings.AUTOLAB_ENV == Environment.PRODUCTION:
        renderer = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer(colors=True)

    structlog.configure(
        processors=shared_processors + [structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
        foreign_pre_chain=shared_processors,
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(log_level)

    for noisy in ("uvicorn.access", "sqlalchemy.engine", "neo4j", "httpx"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Return a bound structlog logger pre-tagged with the given name."""
    return structlog.get_logger(name)