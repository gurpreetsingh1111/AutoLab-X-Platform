"""
AutoLab-X :: Memory Agent
The long-term memory curator. Persists experiment outcomes into the
knowledge graph, extracts durable "discoveries" worth remembering, and
retrieves relevant historical context for other agents (e.g. prior
hypotheses to avoid duplicating, prior failures to avoid repeating).

This agent is the system's link between short-lived pipeline runs and the
permanent, queryable scientific memory in Neo4j.
"""

from __future__ import annotations

from typing import Any, Dict, List
from uuid import UUID

from pydantic import BaseModel, Field

from app.agents.base_agent import AgentExecutionContext, BaseAgent
from app.core.logging import get_logger
from app.database.models import AgentRole
from app.services.knowledge_graph_service import knowledge_graph_service

log = get_logger(__name__)


class MemoryWriteOutput(BaseModel):
    is_significant_discovery: bool
    discovery_summary: str = ""
    significance_score: float = Field(ge=0.0, le=1.0, default=0.0)
    tags: List[str] = Field(default_factory=list)
    related_concepts: List[str] = Field(default_factory=list)


class MemoryAgent(BaseAgent[MemoryWriteOutput]):
    """
    Role: (1) write experiment results + lineage into the knowledge graph,
    (2) use the LLM to judge whether a result constitutes a "discovery"
    worth flagging distinctly, (3) serve retrieval queries for other agents.
    """

    role = AgentRole.MEMORY
    output_schema = MemoryWriteOutput
    name = "memory-agent-v1"

    def capabilities(self) -> List[str]:
        return ["knowledge_persistence", "discovery_extraction", "context_retrieval"]

    def build_prompt(self, context: AgentExecutionContext, **kwargs: Any) -> tuple[str, str]:
        hypothesis_statement: str = kwargs["hypothesis_statement"]
        hypothesis_supported: bool = kwargs["hypothesis_supported"]
        critic_feedback: str = kwargs["critic_feedback"]
        aggregated_metrics: Dict[str, Any] = kwargs["aggregated_metrics"]

        system_prompt = (
            "You are the Memory Agent inside AutoLab-X. You decide whether an "
            "experiment's outcome is significant enough to be recorded as a "
            "distinct 'discovery' in the long-term knowledge graph (as opposed "
            "to a routine, expected result). Significant discoveries include: "
            "unexpected/surprising results, strong hypothesis validation or "
            "invalidation with high confidence, results that contradict prior "
            "findings, or results suggesting promising new research directions. "
            "Be selective — not every completed experiment is a 'discovery'.\n\n"
            f"Output schema (JSON):\n{MemoryWriteOutput.model_json_schema()}"
        )

        user_prompt = (
            f"Hypothesis: {hypothesis_statement}\n"
            f"Supported by evidence: {hypothesis_supported}\n"
            f"Critic feedback: {critic_feedback}\n"
            f"Metrics: {aggregated_metrics}\n\n"
            "Determine if this constitutes a significant discovery. If so, "
            "write a concise discovery_summary (1-2 sentences) suitable for "
            "permanent storage and future retrieval, plus relevant tags."
        )

        return system_prompt, user_prompt

    async def persist_experiment(
        self,
        context: AgentExecutionContext,
        research_goal_title: str,
        domain: str,
        hypothesis_statement: str,
        hypothesis_supported: bool,
        critic_feedback: str,
        aggregated_metrics: Dict[str, Any],
        confidence: float,
        novelty: float,
    ) -> MemoryWriteOutput:
        """
        Primary entry point called by the pipeline orchestrator after the
        Critic Agent finishes. Writes the experiment + hypothesis + outcome
        into Neo4j, and judges discovery-worthiness via the LLM.
        """
        assert context.research_goal_id and context.hypothesis_id and context.experiment_id

        goal_uuid = str(context.research_goal_id)
        hyp_uuid = str(context.hypothesis_id)
        exp_uuid = str(context.experiment_id)

        # Idempotent graph writes — safe even if this step is retried.
        await knowledge_graph_service.add_research_goal_node(goal_uuid, research_goal_title, domain)
        await knowledge_graph_service.add_hypothesis_node(
            hyp_uuid, goal_uuid, hypothesis_statement, domain, confidence, novelty
        )
        await knowledge_graph_service.add_experiment_node(
            exp_uuid, hyp_uuid, f"Experiment for: {hypothesis_statement[:80]}", "completed"
        )
        await knowledge_graph_service.mark_hypothesis_outcome(hyp_uuid, hypothesis_supported)

        # LLM judgement on discovery-worthiness
        result = await self.run(
            context,
            hypothesis_statement=hypothesis_statement,
            hypothesis_supported=hypothesis_supported,
            critic_feedback=critic_feedback,
            aggregated_metrics=aggregated_metrics,
        )

        if not result.success or result.data is None:
            log.warning("memory_agent.discovery_judgement_failed", trace_id=context.trace_id)
            return MemoryWriteOutput(is_significant_discovery=False)

        output = result.data
        if output.is_significant_discovery:
            await knowledge_graph_service.add_discovery_node(
                exp_uuid, output.discovery_summary, output.significance_score
            )
            log.info(
                "memory_agent.discovery_recorded",
                trace_id=context.trace_id,
                summary=output.discovery_summary[:120],
            )

        return output

    async def retrieve_prior_hypotheses(self, domain: str, limit: int = 10) -> List[str]:
        """Used by the Scientist Agent to avoid proposing duplicates."""
        records = await knowledge_graph_service.find_similar_hypotheses(domain=domain, limit=limit)
        return [r.get("statement", "") for r in records if r.get("statement")]

    async def retrieve_domain_summary(self, domain: str) -> Dict[str, Any]:
        return await knowledge_graph_service.get_domain_summary(domain)

    async def retrieve_experiment_lineage(self, experiment_id: UUID) -> Dict[str, Any]:
        return await knowledge_graph_service.get_experiment_lineage(str(experiment_id))


memory_agent = MemoryAgent()