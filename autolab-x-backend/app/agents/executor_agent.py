"""
AutoLab-X :: Executor Agent
Runs the protocol produced by the Planner Agent, step by step, against the
configured execution backend (virtual lab today, real robotics later).
Unlike the other agents, the Executor does not call an LLM for the core
execution loop — it is a deterministic orchestrator over the
ExperimentExecutionService. It DOES use the LLM for one thing: interpreting
ambiguous/failed step output into a structured summary when needed.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List
from uuid import UUID

from pydantic import BaseModel, Field

from app.agents.base_agent import AgentExecutionContext, BaseAgent
from app.core.exceptions import ExperimentExecutionFailedError
from app.core.logging import get_logger
from app.database.models import AgentRole, DomainType
from app.services.experiment_service import experiment_execution_service

log = get_logger(__name__)


class StepOutcome(BaseModel):
    step_number: int
    name: str
    action_type: str
    success: bool
    output: Dict[str, Any]
    duration_ms: float
    error_message: str = ""


class ExecutorOutput(BaseModel):
    """
    Note: ExecutorAgent overrides run() to skip the LLM call path used by
    other agents (it's a deterministic orchestrator), but still produces
    this schema so it composes cleanly with the rest of the pipeline.
    """

    step_outcomes: List[StepOutcome]
    all_steps_succeeded: bool
    total_duration_ms: float
    aggregated_metrics: Dict[str, Any] = Field(default_factory=dict)


class ExecutorAgent(BaseAgent[ExecutorOutput]):
    """
    Role: deterministic execution of an experimental protocol. Captures
    per-step output, aggregates metrics, and surfaces partial failures
    rather than hard-crashing the whole experiment.
    """

    role = AgentRole.EXECUTOR
    output_schema = ExecutorOutput
    name = "executor-agent-v1"

    def capabilities(self) -> List[str]:
        return ["protocol_execution", "virtual_lab_control", "step_orchestration"]

    def build_prompt(self, context: AgentExecutionContext, **kwargs: Any) -> tuple[str, str]:
        # Required by BaseAgent's abstract interface, but the Executor's
        # primary path (execute_protocol) bypasses the LLM entirely.
        # Kept for interface symmetry / future use (e.g. failure triage).
        return (
            "You are the Executor Agent. You summarise experiment step failures concisely.",
            f"Summarise this failure context: {kwargs.get('failure_context', '')}",
        )

    async def execute_protocol(
        self,
        steps: List[Dict[str, Any]],
        domain: DomainType,
        context: AgentExecutionContext,
        max_step_retries: int = 1,
    ) -> ExecutorOutput:
        """
        Primary entry point: runs every step in order, tolerating individual
        step failures (records them) rather than aborting the whole protocol,
        so the Critic Agent gets maximal signal even from partial failures.
        """
        await self.ensure_registered()
        start = time.perf_counter()
        outcomes: List[StepOutcome] = []
        aggregated: Dict[str, Any] = {}

        for step in steps:
            step_number = step.get("step_number", len(outcomes) + 1)
            name = step.get("name", f"step_{step_number}")
            action_type = step.get("action_type", "unknown")
            parameters = step.get("parameters", {})

            outcome = await self._execute_single_step(
                step_number, name, action_type, parameters, domain, max_step_retries
            )
            outcomes.append(outcome)

            if outcome.success:
                for k, v in outcome.output.items():
                    if isinstance(v, (int, float)):
                        aggregated.setdefault(k, []).append(v)

        # Reduce aggregated lists to means for downstream consumers
        reduced_metrics = {
            k: round(sum(vals) / len(vals), 4) for k, vals in aggregated.items() if vals
        }

        total_duration_ms = (time.perf_counter() - start) * 1000
        all_succeeded = all(o.success for o in outcomes)

        log.info(
            "executor_agent.protocol_complete",
            trace_id=context.trace_id,
            n_steps=len(outcomes),
            all_succeeded=all_succeeded,
            duration_ms=round(total_duration_ms, 1),
        )

        return ExecutorOutput(
            step_outcomes=outcomes,
            all_steps_succeeded=all_succeeded,
            total_duration_ms=total_duration_ms,
            aggregated_metrics=reduced_metrics,
        )

    async def _execute_single_step(
        self,
        step_number: int,
        name: str,
        action_type: str,
        parameters: Dict[str, Any],
        domain: DomainType,
        max_retries: int,
    ) -> StepOutcome:
        last_error = ""
        for attempt in range(max_retries + 1):
            try:
                result = await experiment_execution_service.run_step(action_type, parameters, domain)
                if result.success:
                    return StepOutcome(
                        step_number=step_number,
                        name=name,
                        action_type=action_type,
                        success=True,
                        output=result.output,
                        duration_ms=result.duration_ms,
                    )
                last_error = result.error_message or "unknown execution failure"
            except ExperimentExecutionFailedError as exc:
                last_error = str(exc)

            log.warning(
                "executor_agent.step_retry",
                step=name,
                attempt=attempt + 1,
                max_retries=max_retries,
                error=last_error,
            )

        return StepOutcome(
            step_number=step_number,
            name=name,
            action_type=action_type,
            success=False,
            output={},
            duration_ms=0.0,
            error_message=last_error,
        )


executor_agent = ExecutorAgent()