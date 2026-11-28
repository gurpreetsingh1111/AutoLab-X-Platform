"""
AutoLab-X :: Scientist Agent
Generates novel, testable scientific hypotheses for a given research goal.
Cross-checks proposed hypotheses against the Knowledge Graph to avoid
re-proposing already-tested ideas (novelty enforcement).
"""

from __future__ import annotations

from typing import Any, List
from uuid import UUID

from pydantic import BaseModel, Field

from app.agents.base_agent import AgentExecutionContext, BaseAgent
from app.core.logging import get_logger
from app.database.models import AgentRole, DomainType
from app.services.knowledge_graph_service import knowledge_graph_service

log = get_logger(__name__)


class HypothesisCandidate(BaseModel):
    statement: str = Field(..., description="A precise, falsifiable hypothesis statement.")
    rationale: str = Field(..., description="Scientific reasoning grounding the hypothesis.")
    confidence_score: float = Field(ge=0.0, le=1.0)
    novelty_score: float = Field(ge=0.0, le=1.0)
    feasibility_score: float = Field(ge=0.0, le=1.0)
    suggested_variables: List[str] = Field(default_factory=list)
    expected_mechanism: str = ""


class ScientistOutput(BaseModel):
    candidates: List[HypothesisCandidate]
    domain_assessment: str = ""


class ScientistAgent(BaseAgent[ScientistOutput]):
    """
    Role: propose hypotheses grounded in domain knowledge and prior experiment
    history pulled from the knowledge graph.
    """

    role = AgentRole.SCIENTIST
    output_schema = ScientistOutput
    name = "scientist-agent-v1"

    def capabilities(self) -> List[str]:
        return ["hypothesis_generation", "literature_grounding", "novelty_scoring"]

    def build_prompt(self, context: AgentExecutionContext, **kwargs: Any) -> tuple[str, str]:
        goal_title: str = kwargs["goal_title"]
        goal_description: str = kwargs["goal_description"]
        domain: DomainType = kwargs["domain"]
        n_candidates: int = kwargs.get("n_candidates", 3)
        prior_hypotheses: List[str] = kwargs.get("prior_hypotheses", [])
        extra_context: str = kwargs.get("context", "") or ""

        system_prompt = (
            "You are the Scientist Agent inside AutoLab-X, an autonomous closed-loop "
            "research system. Your job is to propose rigorous, falsifiable scientific "
            "hypotheses that advance a given research goal. You think like a careful "
            "domain expert: hypotheses must be specific, mechanistically grounded, "
            "experimentally testable, and—critically—NOVEL relative to prior work. "
            "Avoid vague or untestable claims. Each hypothesis must specify the "
            "independent/dependent variables an experiment would manipulate or measure.\n\n"
            f"Output schema (JSON):\n{ScientistOutput.model_json_schema()}"
        )

        prior_block = (
            "\n".join(f"- {h}" for h in prior_hypotheses) if prior_hypotheses else "(none yet)"
        )

        user_prompt = (
            f"Research Goal: {goal_title}\n"
            f"Description: {goal_description}\n"
            f"Domain: {domain.value}\n"
            f"Additional context: {extra_context or '(none)'}\n\n"
            f"Previously proposed hypotheses to AVOID duplicating:\n{prior_block}\n\n"
            f"Generate exactly {n_candidates} distinct, novel hypothesis candidates. "
            "For each, provide confidence_score (how likely it is true given current "
            "knowledge), novelty_score (how different from prior work), and "
            "feasibility_score (how practical to test with available methods)."
        )

        return system_prompt, user_prompt

    async def post_process(
        self, parsed: ScientistOutput, context: AgentExecutionContext
    ) -> ScientistOutput:
        """Penalise novelty_score for candidates too similar to existing KG hypotheses."""
        if not context.extra.get("domain"):
            return parsed

        domain = context.extra["domain"]
        existing = await knowledge_graph_service.find_similar_hypotheses(domain=domain, limit=20)
        existing_statements = {h.get("statement", "").lower() for h in existing}

        for candidate in parsed.candidates:
            lower_stmt = candidate.statement.lower()
            # Cheap lexical overlap check as a guard rail; the LLM does the heavy lifting.
            overlap = any(
                _jaccard_similarity(lower_stmt, existing_stmt) > 0.6
                for existing_stmt in existing_statements
            )
            if overlap:
                candidate.novelty_score = min(candidate.novelty_score, 0.2)
                log.warning(
                    "scientist_agent.novelty_penalty",
                    statement=candidate.statement[:120],
                )

        # Rank candidates by composite score, best first
        parsed.candidates.sort(
            key=lambda c: 0.4 * c.confidence_score + 0.35 * c.novelty_score + 0.25 * c.feasibility_score,
            reverse=True,
        )
        return parsed


def _jaccard_similarity(a: str, b: str) -> float:
    set_a, set_b = set(a.split()), set(b.split())
    if not set_a or not set_b:
        return 0.0
    return len(set_a & set_b) / len(set_a | set_b)


scientist_agent = ScientistAgent()