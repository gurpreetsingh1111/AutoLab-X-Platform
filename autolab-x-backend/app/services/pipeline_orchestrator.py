"""
AutoLab-X :: Pipeline Orchestrator
The closed-loop conductor: wires together Scientist -> Planner -> Executor
-> Critic -> Memory -> Evolution into the full autonomous discovery cycle.

    ResearchGoal
         |
         v
   [Scientist Agent]  -> Hypothesis candidates (ranked, novelty-checked)
         |
         v
    [Planner Agent]    -> Experimental protocol (steps, variables, controls)
         |
         v
   [Executor Agent]    -> Runs protocol (virtual lab today, robotics later)
         |
         v
    [Critic Agent]     -> Evaluates evidence, computes reward, flags anomalies
         |
         v
    [Memory Agent]     -> Persists to knowledge graph, extracts discoveries
         |
         v
   [Evolution Agent]   -> Updates PPO policy, returns next strategy bias
         |
         v
   (loop back to Scientist Agent for next iteration, strategy-biased)

Every stage is wrapped with self-healing: failures trigger retry/rollback
decisions rather than crashing the whole pipeline.
"""

from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import UUID, uuid4

from sqlalchemy import select

from app.agents.base_agent import AgentExecutionContext
from app.agents.critic_agent import critic_agent
from app.agents.evolution_agent import evolution_agent
from app.agents.executor_agent import executor_agent
from app.agents.memory_agent import memory_agent
from app.agents.planner_agent import planner_agent
from app.agents.scientist_agent import scientist_agent
from app.core.exceptions import (
    ExperimentExecutionFailedError,
    HypothesisNotFoundError,
)
from app.core.logging import get_logger, set_experiment_context
from app.database.models import (
    DomainType,
    Experiment,
    ExperimentResult,
    ExperimentStatus,
    ExperimentStep,
    Hypothesis,
    HypothesisStatus,
    ResearchGoal,
)
from app.database.postgres import get_session
from app.services.self_healing_service import self_healing_service

log = get_logger(__name__)


class PipelineOrchestrator:
    """Coordinates one full closed-loop discovery cycle for a research goal."""

    async def run_full_cycle(
        self,
        goal_title: str,
        goal_description: str,
        domain: DomainType,
        priority: int = 5,
        auto_approve_hypothesis: bool = True,
    ) -> Dict[str, Any]:
        """
        Execute one complete iteration of the closed loop:
        create/fetch goal -> generate hypothesis -> plan -> execute -> critique
        -> memorise -> evolve. Returns a summary dict with all stage outputs.
        """
        trace_id = str(uuid4())
        log.info("pipeline.cycle.start", trace_id=trace_id, goal=goal_title, domain=domain.value)

        goal_id = await self._get_or_create_goal(goal_title, goal_description, domain, priority)
        context = AgentExecutionContext(research_goal_id=goal_id, trace_id=trace_id)

        # ── Stage 1: Scientist ────────────────────────────────────────────────
        prior_hypotheses = await memory_agent.retrieve_prior_hypotheses(domain.value, limit=15)
        scientist_result = await scientist_agent.run(
            context,
            goal_title=goal_title,
            goal_description=goal_description,
            domain=domain,
            n_candidates=3,
            prior_hypotheses=prior_hypotheses,
        )

        if not scientist_result.success or not scientist_result.data or not scientist_result.data.candidates:
            await self_healing_service.log_event(
                "pipeline_stage_failed", "pipeline_orchestrator",
                "Scientist Agent produced no usable hypothesis candidates.",
                severity="error", details={"trace_id": trace_id},
            )
            return {"trace_id": trace_id, "status": "failed", "stage": "scientist", "error": scientist_result.error}

        top_candidate = scientist_result.data.candidates[0]
        hypothesis_id = await self._persist_hypothesis(goal_id, top_candidate, auto_approve_hypothesis)
        context.hypothesis_id = hypothesis_id

        if not auto_approve_hypothesis:
            log.info("pipeline.cycle.paused_for_approval", trace_id=trace_id, hypothesis_id=str(hypothesis_id))
            return {
                "trace_id": trace_id,
                "status": "awaiting_human_approval",
                "hypothesis_id": str(hypothesis_id),
                "candidates": [c.model_dump() for c in scientist_result.data.candidates],
            }

        return await self.continue_cycle_from_hypothesis(hypothesis_id, context)

    async def continue_cycle_from_hypothesis(
        self, hypothesis_id: UUID, context: Optional[AgentExecutionContext] = None
    ) -> Dict[str, Any]:
        """
        Resume the pipeline once a hypothesis is approved (either auto- or
        human-approved). Runs Planner -> Executor -> Critic -> Memory -> Evolution.
        """
        hypothesis, goal = await self._fetch_hypothesis_and_goal(hypothesis_id)
        context = context or AgentExecutionContext(
            research_goal_id=goal.id, hypothesis_id=hypothesis_id, trace_id=str(uuid4())
        )
        context.hypothesis_id = hypothesis_id
        trace_id = context.trace_id

        experiment_id = await self._create_experiment_record(goal.id, hypothesis_id, hypothesis.statement)
        context.experiment_id = experiment_id
        set_experiment_context(str(experiment_id))

        # ── Stage 2: Planner ──────────────────────────────────────────────────
        await self._update_experiment_status(experiment_id, ExperimentStatus.PLANNING)
        planner_result = await planner_agent.run(
            context,
            hypothesis_statement=hypothesis.statement,
            hypothesis_rationale=hypothesis.rationale,
            domain=goal.domain.value,
        )
        if not planner_result.success or not planner_result.data:
            return await self._fail_experiment(experiment_id, "planner_stage_failed", planner_result.error, trace_id)

        protocol = planner_result.data
        await self._persist_protocol(experiment_id, protocol)

        # ── Stage 3: Executor ─────────────────────────────────────────────────
        await self._update_experiment_status(experiment_id, ExperimentStatus.EXECUTING)
        try:
            executor_output = await executor_agent.execute_protocol(
                steps=[s.model_dump() for s in protocol.steps],
                domain=goal.domain,
                context=context,
            )
        except ExperimentExecutionFailedError as exc:
            decision = await self_healing_service.handle_experiment_failure(
                experiment_id, str(exc), retry_count=0
            )
            return {
                "trace_id": trace_id, "status": "failed", "stage": "executor",
                "error": str(exc), "self_healing_decision": decision,
            }

        # ── Stage 4: Critic ───────────────────────────────────────────────────
        await self._update_experiment_status(experiment_id, ExperimentStatus.ANALYZING)
        step_failures = sum(1 for o in executor_output.step_outcomes if not o.success)
        context.extra["step_failures"] = step_failures
        context.extra["total_steps"] = len(executor_output.step_outcomes)

        critic_result = await critic_agent.run(
            context,
            hypothesis_statement=hypothesis.statement,
            aggregated_metrics=executor_output.aggregated_metrics,
            step_failures=step_failures,
            total_steps=len(executor_output.step_outcomes),
            success_criteria=protocol.success_criteria,
            statistical_flags=[],
        )
        if not critic_result.success or not critic_result.data:
            return await self._fail_experiment(experiment_id, "critic_stage_failed", critic_result.error, trace_id)

        critique = critic_result.data
        await self._persist_result(experiment_id, executor_output, critique)

        # ── Stage 5: Memory ───────────────────────────────────────────────────
        await memory_agent.persist_experiment(
            context,
            research_goal_title=goal.title,
            domain=goal.domain.value,
            hypothesis_statement=hypothesis.statement,
            hypothesis_supported=critique.hypothesis_supported,
            critic_feedback=critique.feedback,
            aggregated_metrics=executor_output.aggregated_metrics,
            confidence=hypothesis.confidence_score,
            novelty=hypothesis.novelty_score,
        )

        # ── Stage 6: Evolution ────────────────────────────────────────────────
        evolution_output = await evolution_agent.evolve(
            context,
            domain=goal.domain,
            success_score=critique.reward_components.success_score,
            novelty_score=critique.reward_components.novelty_score,
            efficiency_score=critique.reward_components.efficiency_score,
            agent_error_rate=step_failures / max(len(executor_output.step_outcomes), 1),
            iteration_count=1,
        )

        final_status = (
            ExperimentStatus.COMPLETED
            if critique.recommended_next_action in ("validate", "abandon")
            else ExperimentStatus.HEALING
        )
        await self._finalise_experiment(experiment_id, final_status, evolution_output["composite_reward"])

        log.info(
            "pipeline.cycle.complete",
            trace_id=trace_id,
            experiment_id=str(experiment_id),
            hypothesis_supported=critique.hypothesis_supported,
            composite_reward=evolution_output["composite_reward"],
        )

        return {
            "trace_id": trace_id,
            "status": "completed",
            "experiment_id": str(experiment_id),
            "hypothesis_id": str(hypothesis_id),
            "hypothesis_supported": critique.hypothesis_supported,
            "critic_feedback": critique.feedback,
            "composite_reward": evolution_output["composite_reward"],
            "next_strategy": evolution_output["next_action"],
            "evolution_rationale": evolution_output["rationale"],
        }

    # ── Persistence helpers ────────────────────────────────────────────────────
    async def _get_or_create_goal(
        self, title: str, description: str, domain: DomainType, priority: int
    ) -> UUID:
        async with get_session() as session:
            result = await session.execute(
                select(ResearchGoal).where(ResearchGoal.title == title, ResearchGoal.domain == domain)
            )
            existing = result.scalar_one_or_none()
            if existing:
                return existing.id

            goal = ResearchGoal(title=title, description=description, domain=domain, priority=priority)
            session.add(goal)
            await session.flush()
            return goal.id

    async def _persist_hypothesis(self, goal_id: UUID, candidate: Any, auto_approve: bool) -> UUID:
        async with get_session() as session:
            hypothesis = Hypothesis(
                research_goal_id=goal_id,
                statement=candidate.statement,
                rationale=candidate.rationale,
                confidence_score=candidate.confidence_score,
                novelty_score=candidate.novelty_score,
                feasibility_score=candidate.feasibility_score,
                status=HypothesisStatus.APPROVED if auto_approve else HypothesisStatus.GENERATED,
            )
            session.add(hypothesis)
            await session.flush()
            return hypothesis.id

    async def _fetch_hypothesis_and_goal(self, hypothesis_id: UUID) -> tuple[Hypothesis, ResearchGoal]:
        async with get_session() as session:
            hypothesis = await session.get(Hypothesis, hypothesis_id)
            if not hypothesis:
                raise HypothesisNotFoundError(f"Hypothesis {hypothesis_id} not found")
            goal = await session.get(ResearchGoal, hypothesis.research_goal_id)
            if not goal:
                raise HypothesisNotFoundError(f"Research goal for hypothesis {hypothesis_id} not found")
            # Detach-safe copies (avoid lazy-load issues after session closes)
            session.expunge(hypothesis)
            session.expunge(goal)
            return hypothesis, goal

    async def _create_experiment_record(self, goal_id: UUID, hypothesis_id: UUID, hyp_statement: str) -> UUID:
        async with get_session() as session:
            experiment = Experiment(
                research_goal_id=goal_id,
                hypothesis_id=hypothesis_id,
                title=f"Test: {hyp_statement[:200]}",
                description=f"Auto-generated experiment testing hypothesis: {hyp_statement}",
                status=ExperimentStatus.PENDING,
                started_at=datetime.now(timezone.utc),
            )
            session.add(experiment)
            await session.flush()
            return experiment.id

    async def _update_experiment_status(self, experiment_id: UUID, status: ExperimentStatus) -> None:
        async with get_session() as session:
            experiment = await session.get(Experiment, experiment_id)
            if experiment:
                experiment.status = status

    async def _persist_protocol(self, experiment_id: UUID, protocol: Any) -> None:
        async with get_session() as session:
            experiment = await session.get(Experiment, experiment_id)
            if experiment:
                experiment.protocol = protocol.model_dump()
            for step in protocol.steps:
                session.add(
                    ExperimentStep(
                        experiment_id=experiment_id,
                        step_number=step.step_number,
                        name=step.name,
                        description=step.description,
                        expected_output=step.expected_output,
                        status="pending",
                    )
                )

    async def _persist_result(self, experiment_id: UUID, executor_output: Any, critique: Any) -> None:
        async with get_session() as session:
            # Update step records with actual outcomes
            result = await session.execute(
                select(ExperimentStep).where(ExperimentStep.experiment_id == experiment_id)
            )
            step_rows = {s.step_number: s for s in result.scalars().all()}
            for outcome in executor_output.step_outcomes:
                row = step_rows.get(outcome.step_number)
                if row:
                    row.actual_output = outcome.output
                    row.status = "completed" if outcome.success else "failed"
                    row.duration_ms = outcome.duration_ms
                    row.error_message = outcome.error_message or None

            exp_result = ExperimentResult(
                experiment_id=experiment_id,
                raw_data={"step_outcomes": [o.model_dump() for o in executor_output.step_outcomes]},
                processed_metrics=executor_output.aggregated_metrics,
                hypothesis_supported=critique.hypothesis_supported,
                anomalies_detected=bool(critique.anomalies),
                anomaly_details={"anomalies": [a.model_dump() for a in critique.anomalies]},
                critic_feedback=critique.feedback,
                critic_score=critique.critic_score,
            )
            session.add(exp_result)

    async def _finalise_experiment(
        self, experiment_id: UUID, status: ExperimentStatus, reward: float
    ) -> None:
        async with get_session() as session:
            experiment = await session.get(Experiment, experiment_id)
            if experiment:
                experiment.status = status
                experiment.reward_score = reward
                experiment.completed_at = datetime.now(timezone.utc)
                if experiment.started_at:
                    started = experiment.started_at
                    completed = experiment.completed_at
                    experiment.duration_seconds = (completed - started).total_seconds()

    async def _fail_experiment(
        self, experiment_id: UUID, stage: str, error: Optional[str], trace_id: str
    ) -> Dict[str, Any]:
        decision = await self_healing_service.handle_experiment_failure(
            experiment_id, error or stage, retry_count=0
        )
        return {
            "trace_id": trace_id,
            "status": "failed",
            "stage": stage,
            "error": error,
            "self_healing_decision": decision,
        }


pipeline_orchestrator = PipelineOrchestrator()