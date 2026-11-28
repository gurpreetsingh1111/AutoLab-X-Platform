"""
AutoLab-X :: Planner Agent
Translates an approved hypothesis into a concrete, step-by-step experimental
protocol that the Executor Agent can run (in simulation now, on real
robotic/lab hardware later via the same interface).
"""

from __future__ import annotations

from typing import Any, Dict, List
from uuid import UUID

from pydantic import BaseModel, Field

from app.agents.base_agent import AgentExecutionContext, BaseAgent
from app.core.logging import get_logger
from app.database.models import AgentRole

log = get_logger(__name__)


class PlannedStep(BaseModel):
    step_number: int
    name: str
    description: str
    action_type: str = Field(
        description="Machine-actionable category, e.g. 'prepare_material', "
        "'run_simulation', 'measure', 'analyze', 'control_check'."
    )
    parameters: Dict[str, Any] = Field(default_factory=dict)
    expected_output: str
    estimated_duration_seconds: float = 60.0
    safety_notes: str = ""


class PlannerOutput(BaseModel):
    experiment_title: str
    experiment_description: str
    steps: List[PlannedStep]
    independent_variables: List[str] = Field(default_factory=list)
    dependent_variables: List[str] = Field(default_factory=list)
    controls: List[str] = Field(default_factory=list)
    success_criteria: str
    estimated_total_duration_seconds: float = 0.0


class PlannerAgent(BaseAgent[PlannerOutput]):
    """
    Role: experimental design. Converts a hypothesis into a reproducible,
    ordered protocol with explicit variables, controls, and success criteria —
    the scientific-method backbone of the whole pipeline.
    """

    role = AgentRole.PLANNER
    output_schema = PlannerOutput
    name = "planner-agent-v1"

    def capabilities(self) -> List[str]:
        return ["experiment_design", "protocol_generation", "variable_isolation"]

    def build_prompt(self, context: AgentExecutionContext, **kwargs: Any) -> tuple[str, str]:
        hypothesis_statement: str = kwargs["hypothesis_statement"]
        hypothesis_rationale: str = kwargs["hypothesis_rationale"]
        domain: str = kwargs.get("domain", "general")
        available_methods: List[str] = kwargs.get(
            "available_methods",
            ["computational_simulation", "literature_synthesis", "virtual_assay"],
        )

        system_prompt = (
            "You are the Planner Agent inside AutoLab-X. Given a scientific "
            "hypothesis, design a rigorous, reproducible experimental protocol "
            "to test it. Follow sound experimental-design principles: isolate "
            "independent variables, define dependent variables precisely, "
            "include appropriate controls, and define unambiguous success "
            "criteria BEFORE the experiment runs (to prevent post-hoc rationalisation). "
            "Each step must be atomic and machine-actionable — assume execution "
            "happens either in simulation or via a robotic lab executor with the "
            "given available_methods.\n\n"
            f"Output schema (JSON):\n{PlannerOutput.model_json_schema()}"
        )

        user_prompt = (
            f"Hypothesis: {hypothesis_statement}\n"
            f"Rationale: {hypothesis_rationale}\n"
            f"Domain: {domain}\n"
            f"Available execution methods: {', '.join(available_methods)}\n\n"
            "Design a step-by-step experimental protocol (4-10 steps) that "
            "rigorously tests this hypothesis. Define clear success criteria."
        )

        return system_prompt, user_prompt

    async def post_process(
        self, parsed: PlannerOutput, context: AgentExecutionContext
    ) -> PlannerOutput:
        # Ensure step numbers are sequential and duration totals are consistent.
        for i, step in enumerate(parsed.steps, start=1):
            step.step_number = i
        parsed.estimated_total_duration_seconds = sum(
            s.estimated_duration_seconds for s in parsed.steps
        )
        if not parsed.steps:
            log.warning("planner_agent.empty_protocol", trace_id=context.trace_id)
        return parsed


planner_agent = PlannerAgent()