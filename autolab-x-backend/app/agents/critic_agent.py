"""
AutoLab-X :: Critic Agent
Evaluates raw experiment results against the original hypothesis. Produces
the structured reward signal (success / novelty / efficiency components)
that feeds the Evolution Agent's PPO update, plus statistical anomaly
detection that feeds the Self-Healing Service.
"""

from __future__ import annotations

import statistics
from typing import Any, Dict, List
from uuid import UUID

from pydantic import BaseModel, Field

from app.agents.base_agent import AgentExecutionContext, BaseAgent
from app.core.logging import get_logger
from app.core.settings import settings
from app.database.models import AgentRole

log = get_logger(__name__)


class RewardComponents(BaseModel):
    success_score: float = Field(ge=0.0, le=10.0)
    novelty_score: float = Field(ge=0.0, le=10.0)
    efficiency_score: float = Field(ge=0.0, le=10.0)


class AnomalyFlag(BaseModel):
    metric: str
    observed_value: float
    z_score: float
    severity: str  # low | medium | high | critical


class CriticOutput(BaseModel):
    hypothesis_supported: bool
    confidence: float = Field(ge=0.0, le=1.0)
    critic_score: float = Field(ge=0.0, le=10.0)
    reward_components: RewardComponents
    feedback: str
    anomalies: List[AnomalyFlag] = Field(default_factory=list)
    recommended_next_action: str  # validate | retry | abandon | refine_hypothesis


class CriticAgent(BaseAgent[CriticOutput]):
    """
    Role: scientific peer review. Judges whether results actually support
    the hypothesis (not just whether the experiment "ran"), and computes
    the multi-component reward that drives system-wide self-evolution.
    """

    role = AgentRole.CRITIC
    output_schema = CriticOutput
    name = "critic-agent-v1"

    def capabilities(self) -> List[str]:
        return ["result_evaluation", "reward_computation", "anomaly_detection"]

    def build_prompt(self, context: AgentExecutionContext, **kwargs: Any) -> tuple[str, str]:
        hypothesis_statement: str = kwargs["hypothesis_statement"]
        aggregated_metrics: Dict[str, Any] = kwargs["aggregated_metrics"]
        step_failures: int = kwargs.get("step_failures", 0)
        total_steps: int = kwargs.get("total_steps", 1)
        success_criteria: str = kwargs.get("success_criteria", "")
        statistical_flags: List[Dict[str, Any]] = kwargs.get("statistical_flags", [])

        system_prompt = (
            "You are the Critic Agent inside AutoLab-X — a rigorous, skeptical "
            "scientific reviewer. Your job is to determine whether experimental "
            "results genuinely support the stated hypothesis, not to be "
            "agreeable. Be honest about ambiguous or weak evidence. Score "
            "reward_components on a 0-10 scale:\n"
            "  - success_score: did the experiment achieve its success criteria?\n"
            "  - novelty_score: how scientifically interesting/unexpected is this finding?\n"
            "  - efficiency_score: how resource-efficient was the experiment "
            "(fewer failed steps, faster execution = higher score)?\n"
            "Flag any statistically anomalous metrics provided to you. "
            "recommended_next_action must be one of: validate, retry, abandon, refine_hypothesis.\n\n"
            f"Output schema (JSON):\n{CriticOutput.model_json_schema()}"
        )

        user_prompt = (
            f"Hypothesis: {hypothesis_statement}\n"
            f"Success criteria (defined before the experiment ran): {success_criteria}\n"
            f"Aggregated experiment metrics: {aggregated_metrics}\n"
            f"Step failures: {step_failures}/{total_steps}\n"
            f"Pre-computed statistical anomaly flags: {statistical_flags or '(none detected)'}\n\n"
            "Evaluate whether the hypothesis is supported, score the reward "
            "components, and recommend the next action."
        )

        return system_prompt, user_prompt

    async def post_process(self, parsed: CriticOutput, context: AgentExecutionContext) -> CriticOutput:
        # Hard guard rail: if more than half the steps failed, never allow "validate"
        step_failures = context.extra.get("step_failures", 0)
        total_steps = context.extra.get("total_steps", 1) or 1
        if step_failures / total_steps > 0.5 and parsed.recommended_next_action == "validate":
            log.warning(
                "critic_agent.override_validate",
                reason="majority_step_failure",
                trace_id=context.trace_id,
            )
            parsed.recommended_next_action = "retry"
            parsed.hypothesis_supported = False
        return parsed

    @staticmethod
    def detect_statistical_anomalies(
        metric_name: str, observed: float, historical_values: List[float]
    ) -> AnomalyFlag | None:
        """
        Pure statistical z-score anomaly check, run BEFORE the LLM call so the
        Critic Agent has objective signal rather than relying purely on LLM
        judgement. Used by the pipeline orchestrator to build statistical_flags.
        """
        if len(historical_values) < 3:
            return None  # not enough history for meaningful z-score

        mean = statistics.mean(historical_values)
        stdev = statistics.pstdev(historical_values) or 1e-6
        z = (observed - mean) / stdev

        if abs(z) < settings.HEALING_ANOMALY_THRESHOLD:
            return None

        severity = "critical" if abs(z) > 4 else "high" if abs(z) > 3 else "medium"
        return AnomalyFlag(
            metric=metric_name, observed_value=observed, z_score=round(z, 2), severity=severity
        )


critic_agent = CriticAgent()