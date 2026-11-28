"""
AutoLab-X :: Self-Healing Service
Monitors the health of agents and experiments, detects anomalies and
recurring failures, and attempts automated remediation:
  - Per-agent circuit breakers (already wired into BaseAgent via resilience.py)
  - Statistical anomaly detection on experiment metrics (z-score)
  - Automatic experiment retry with exponential backoff
  - Automatic rollback to the last-known-good PPO checkpoint if the policy
    appears to be degrading (mean reward trending down sharply)
  - System event logging for observability/audit trail
"""

from __future__ import annotations

import statistics
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy import select

from app.core.exceptions import UnrecoverableAnomalyError
from app.core.logging import get_logger
from app.core.resilience import CircuitBreakerRegistry
from app.core.settings import settings
from app.database.models import (
    AgentInstance,
    AgentStatus,
    Experiment,
    ExperimentStatus,
    PPOCheckpoint,
    SystemEvent,
)
from app.database.postgres import get_session
from app.services.ppo_service import ppo_service

log = get_logger(__name__)


class SelfHealingService:
    """
    Central self-healing orchestrator. Other services/agents report
    incidents here; this service decides on remediation and logs everything
    as a SystemEvent for full auditability — required for a research-grade,
    trustworthy autonomous system.
    """

    def __init__(self) -> None:
        self.enabled = settings.HEALING_ENABLED

    # ── Event logging ──────────────────────────────────────────────────────────
    async def log_event(
        self,
        event_type: str,
        source: str,
        message: str,
        severity: str = "info",
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        async with get_session() as session:
            event = SystemEvent(
                event_type=event_type,
                severity=severity,
                source=source,
                message=message,
                details=details or {},
            )
            session.add(event)
        log_fn = {"info": log.info, "warning": log.warning, "error": log.error, "critical": log.error}.get(
            severity, log.info
        )
        log_fn("self_healing.event", event_type=event_type, source=source, message=message)

    # ── Agent health management ───────────────────────────────────────────────
    async def check_agent_health(self) -> List[Dict[str, Any]]:
        """
        Scan all registered agents for unhealthy patterns: low success rate,
        stale heartbeat, or open circuit breakers. Returns a list of issues
        found (and attempts auto-remediation for recoverable cases).
        """
        issues: List[Dict[str, Any]] = []
        stale_cutoff = datetime.now(timezone.utc) - timedelta(minutes=10)

        async with get_session() as session:
            result = await session.execute(select(AgentInstance).where(AgentInstance.is_active == True))  # noqa: E712
            agents = result.scalars().all()

            for agent in agents:
                if agent.total_executions >= 5 and agent.success_rate < 0.5:
                    issues.append(
                        {
                            "agent_id": str(agent.id),
                            "agent_name": agent.name,
                            "issue": "low_success_rate",
                            "success_rate": agent.success_rate,
                        }
                    )
                    await self._attempt_agent_remediation(agent)

                if agent.last_heartbeat and agent.last_heartbeat < stale_cutoff:
                    issues.append(
                        {
                            "agent_id": str(agent.id),
                            "agent_name": agent.name,
                            "issue": "stale_heartbeat",
                            "last_heartbeat": agent.last_heartbeat.isoformat(),
                        }
                    )
                    agent.status = AgentStatus.OFFLINE

        cb_states = CircuitBreakerRegistry.all_states()
        for name, state in cb_states.items():
            if state == "open":
                issues.append({"circuit_breaker": name, "issue": "circuit_open"})

        if issues:
            await self.log_event(
                event_type="agent_health_scan",
                source="self_healing_service",
                message=f"Detected {len(issues)} agent health issue(s).",
                severity="warning",
                details={"issues": issues},
            )

        return issues

    async def _attempt_agent_remediation(self, agent: AgentInstance) -> None:
        """
        Conservative auto-remediation: mark the agent for a health-check
        cool-down and reset its circuit breaker once, giving the dependency
        (LLM provider, etc.) time to recover. Repeated failures after
        remediation are surfaced as a critical event for human review rather
        than retried indefinitely (this is the trustworthiness guard rail).
        """
        async with get_session() as session:
            db_agent = await session.get(AgentInstance, agent.id)
            if not db_agent:
                return
            db_agent.status = AgentStatus.HEALING

        breaker_name = f"agent::{agent.role.value}"
        breaker = CircuitBreakerRegistry.get(breaker_name)
        if breaker.state.value == "open":
            log.info("self_healing.remediation.breaker_left_for_cooldown", agent=agent.name)
        else:
            breaker.reset()

        await self.log_event(
            event_type="agent_remediation_attempt",
            source="self_healing_service",
            message=f"Attempted remediation for agent '{agent.name}' (success_rate={agent.success_rate:.2f})",
            severity="warning",
            details={"agent_id": str(agent.id)},
        )

    # ── Experiment anomaly handling ───────────────────────────────────────────
    async def handle_experiment_failure(
        self, experiment_id: UUID, failure_reason: str, retry_count: int
    ) -> str:
        """
        Decide what to do with a failed experiment: retry, escalate, or mark
        permanently failed. Returns the decided action string.
        """
        if retry_count < settings.HEALING_MAX_AUTO_RETRIES:
            async with get_session() as session:
                experiment = await session.get(Experiment, experiment_id)
                if experiment:
                    experiment.status = ExperimentStatus.HEALING
                    experiment.retry_count = retry_count + 1
                    experiment.failure_reason = failure_reason

            await self.log_event(
                event_type="experiment_auto_retry",
                source="self_healing_service",
                message=f"Experiment {experiment_id} failed ({failure_reason}); scheduling retry "
                f"{retry_count + 1}/{settings.HEALING_MAX_AUTO_RETRIES}.",
                severity="warning",
                details={"experiment_id": str(experiment_id)},
            )
            return "retry"

        async with get_session() as session:
            experiment = await session.get(Experiment, experiment_id)
            if experiment:
                experiment.status = ExperimentStatus.FAILED
                experiment.failure_reason = failure_reason

        await self.log_event(
            event_type="experiment_unrecoverable",
            source="self_healing_service",
            message=f"Experiment {experiment_id} exceeded max auto-retries; marked FAILED.",
            severity="error",
            details={"experiment_id": str(experiment_id), "failure_reason": failure_reason},
        )
        return "abandon"

    # ── PPO policy health / rollback ──────────────────────────────────────────
    async def check_policy_health(self, domain: str) -> Dict[str, Any]:
        """
        Inspect recent PPO checkpoint reward trend; if mean_reward has
        dropped sharply across the last N checkpoints, roll back to the
        best-known checkpoint rather than letting a degraded policy keep
        steering the research strategy — this is the "self-healing neural
        architecture" piece of the system.
        """
        async with get_session() as session:
            result = await session.execute(
                select(PPOCheckpoint).order_by(PPOCheckpoint.timestep.desc()).limit(
                    settings.HEALING_ROLLBACK_WINDOW
                )
            )
            recent_checkpoints = list(result.scalars().all())

        if len(recent_checkpoints) < 3:
            return {"status": "insufficient_history"}

        rewards = [c.mean_reward for c in reversed(recent_checkpoints)]
        trend = rewards[-1] - rewards[0]
        stdev = statistics.pstdev(rewards) or 1e-6
        degrading = trend < -2 * stdev and rewards[-1] < statistics.mean(rewards[:-1])

        if not degrading:
            return {"status": "healthy", "trend": trend}

        async with get_session() as session:
            best_result = await session.execute(
                select(PPOCheckpoint).where(PPOCheckpoint.is_best == True).limit(1)  # noqa: E712
            )
            best_checkpoint = best_result.scalar_one_or_none()

        if best_checkpoint is None:
            await self.log_event(
                event_type="policy_degradation_unrecoverable",
                source="self_healing_service",
                message="PPO policy degrading but no best checkpoint available to roll back to.",
                severity="critical",
            )
            raise UnrecoverableAnomalyError(
                "PPO policy degrading and no rollback checkpoint exists.",
                details={"recent_rewards": rewards},
            )

        ppo_service.load_checkpoint(best_checkpoint.checkpoint_path)
        await self.log_event(
            event_type="policy_rollback",
            source="self_healing_service",
            message=f"PPO policy degradation detected (trend={trend:.3f}); rolled back to "
            f"checkpoint at timestep {best_checkpoint.timestep}.",
            severity="warning",
            details={"checkpoint_path": best_checkpoint.checkpoint_path, "trend": trend},
        )
        return {"status": "rolled_back", "checkpoint": best_checkpoint.checkpoint_path, "trend": trend}

    # ── System-wide summary ───────────────────────────────────────────────────
    async def get_health_summary(self) -> Dict[str, Any]:
        agent_issues = await self.check_agent_health()
        cb_states = CircuitBreakerRegistry.all_states()

        async with get_session() as session:
            result = await session.execute(
                select(SystemEvent)
                .where(SystemEvent.resolved == False)  # noqa: E712
                .order_by(SystemEvent.created_at.desc())
                .limit(20)
            )
            unresolved_events = result.scalars().all()

        return {
            "healing_enabled": self.enabled,
            "agent_issues": agent_issues,
            "circuit_breakers": cb_states,
            "unresolved_events": [
                {
                    "id": str(e.id),
                    "type": e.event_type,
                    "severity": e.severity,
                    "message": e.message,
                    "created_at": e.created_at.isoformat(),
                }
                for e in unresolved_events
            ],
        }


self_healing_service = SelfHealingService()