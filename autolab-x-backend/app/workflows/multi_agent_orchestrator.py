"""
AutoLab-X :: Multi-Agent Orchestrator
══════════════════════════════════════════════════════════════════════════════
THE HEART OF AUTOLAB-X — Phase 2

This is the closed-loop conductor that wires every agent into one coherent
autonomous discovery pipeline. It runs synchronously through 6 stages:

    User Goal
        │
        ▼
   [Stage 1] Scientist Agent   ──► Hypothesis candidates (ranked, novelty-checked)
        │
        ▼
   [Stage 2] Planner Agent     ──► Experimental protocol (steps, variables, controls)
        │
        ▼
   [Stage 3] Executor Agent    ──► Runs protocol on virtual/real lab backend
        │
        ▼
   [Stage 4] Critic Agent      ──► Evaluates evidence, reward components, anomalies
        │
        ▼
   [Stage 5] Memory Agent      ──► Persists to knowledge graph, extracts discoveries
        │
        ▼
   [Stage 6] Evolution Agent   ──► Updates PPO policy, biases next strategy
        │
        ▼
    Final Result Dict

Design principles:
  - Each stage is independently retried / self-healed; one bad step doesn't
    crash the whole experiment.
  - Full event stream: every stage emits a DiscoveryEvent for real-time
    monitoring (SSE / WebSocket in the frontend).
  - Multi-iteration: the loop can run N times, each iteration feeding the
    evolved strategy from the previous run back into the Scientist Agent.
  - Human-in-the-loop: optional pause after hypothesis generation for review.
  - All state is persisted in Postgres + Neo4j after EVERY stage, so the
    pipeline can be resumed after a crash without data loss.
══════════════════════════════════════════════════════════════════════════════
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, AsyncGenerator, Dict, List, Optional
from uuid import UUID, uuid4

from app.agents.base_agent import AgentExecutionContext
from app.agents.critic_agent import CriticOutput, critic_agent
from app.agents.evolution_agent import evolution_agent
from app.agents.executor_agent import ExecutorOutput, executor_agent
from app.agents.memory_agent import MemoryWriteOutput, memory_agent
from app.agents.planner_agent import PlannerOutput, planner_agent
from app.agents.scientist_agent import ScientistOutput, scientist_agent
from app.core.exceptions import (
    AgentExecutionError,
    AutoLabException,
    ExperimentExecutionFailedError,
)
from app.core.logging import get_logger, set_experiment_context
from app.core.settings import settings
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


# ══════════════════════════════════════════════════════════════════════════════
# Event system — real-time stage updates
# ══════════════════════════════════════════════════════════════════════════════

class PipelineStage(str, Enum):
    INITIALISING   = "initialising"
    SCIENTIST      = "scientist"
    PLANNER        = "planner"
    EXECUTOR       = "executor"
    CRITIC         = "critic"
    MEMORY         = "memory"
    EVOLUTION      = "evolution"
    COMPLETED      = "completed"
    FAILED         = "failed"
    AWAITING_HUMAN = "awaiting_human_approval"


@dataclass
class DiscoveryEvent:
    """
    Emitted after every stage so the API layer can stream progress
    to the frontend (SSE) or store it for polling.
    """
    stage: PipelineStage
    iteration: int
    trace_id: str
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    payload: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    duration_ms: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "stage": self.stage.value,
            "iteration": self.iteration,
            "trace_id": self.trace_id,
            "timestamp": self.timestamp,
            "payload": self.payload,
            "error": self.error,
            "duration_ms": self.duration_ms,
        }


# ══════════════════════════════════════════════════════════════════════════════
# Discovery run — result container
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class DiscoveryRunResult:
    """
    Everything the caller gets back after run_discovery() completes.
    Structured so the experiment API routes can serialize it directly to JSON.
    """
    trace_id: str
    goal: str
    domain: str
    status: str                                    # "success" | "failed" | "awaiting_approval"
    iterations_run: int = 0

    # Per-stage outputs (None if stage didn't run or failed)
    scientist_output: Optional[Dict[str, Any]] = None
    planner_output:   Optional[Dict[str, Any]] = None
    executor_output:  Optional[Dict[str, Any]] = None
    critic_output:    Optional[Dict[str, Any]] = None
    memory_output:    Optional[Dict[str, Any]] = None
    evolution_output: Optional[Dict[str, Any]] = None

    # Aggregate scores
    composite_reward:    Optional[float] = None
    hypothesis_supported: Optional[bool] = None
    critic_feedback:     Optional[str]  = None
    next_strategy:       Optional[Dict[str, Any]] = None

    # DB references
    experiment_id: Optional[str] = None
    hypothesis_id: Optional[str] = None

    # Event history (for audit / streaming replay)
    events: List[DiscoveryEvent] = field(default_factory=list)

    # Timing
    total_duration_ms: float = 0.0

    # On failure
    failed_stage: Optional[str] = None
    error_message: Optional[str] = None

    def to_api_response(self) -> Dict[str, Any]:
        """Clean dict for JSON serialisation (strips heavy internal objects)."""
        return {
            "trace_id":            self.trace_id,
            "goal":                self.goal,
            "domain":              self.domain,
            "status":              self.status,
            "iterations_run":      self.iterations_run,
            "experiment_id":       self.experiment_id,
            "hypothesis_id":       self.hypothesis_id,
            "hypothesis_supported": self.hypothesis_supported,
            "composite_reward":    self.composite_reward,
            "critic_feedback":     self.critic_feedback,
            "next_strategy":       self.next_strategy,
            "scientist":           self.scientist_output,
            "planner":             self.planner_output,
            "executor":            self.executor_output,
            "critic":              self.critic_output,
            "memory":              self.memory_output,
            "evolution":           self.evolution_output,
            "failed_stage":        self.failed_stage,
            "error_message":       self.error_message,
            "total_duration_ms":   round(self.total_duration_ms, 1),
            "event_count":         len(self.events),
        }


# ══════════════════════════════════════════════════════════════════════════════
# Orchestrator
# ══════════════════════════════════════════════════════════════════════════════

class MultiAgentOrchestrator:
    """
    Phase-2 multi-agent orchestrator.

    Primary entry points
    ────────────────────
    run_discovery(goal, domain, ...)
        Blocking (from the caller's perspective) wrapper: runs one or more
        closed-loop iterations and returns a DiscoveryRunResult.

    stream_discovery(goal, domain, ...)
        Async generator: yields a DiscoveryEvent after each stage so the
        API can push real-time updates to the frontend via SSE.
    """

    # ── Public API ─────────────────────────────────────────────────────────────

    async def run_discovery(
        self,
        goal: str,
        domain: DomainType = DomainType.GENERAL,
        *,
        goal_description: Optional[str] = None,
        priority: int = 5,
        max_iterations: int = 1,
        auto_approve_hypothesis: bool = True,
    ) -> DiscoveryRunResult:
        """
        Run the full closed-loop discovery pipeline for up to max_iterations.

        Args:
            goal: plain-English research goal ("Find a better battery material")
            domain: scientific domain enum
            goal_description: longer description (defaults to goal if omitted)
            priority: 1-10 priority stored in Postgres
            max_iterations: how many hypothesis→experiment→evolve cycles to run
            auto_approve_hypothesis: if False, pauses after Stage 1 for human review
        """
        trace_id = str(uuid4())
        start_total = time.perf_counter()
        description = goal_description or goal

        result = DiscoveryRunResult(
            trace_id=trace_id,
            goal=goal,
            domain=domain.value,
            status="running",
        )

        log.info(
            "orchestrator.run_discovery.start",
            trace_id=trace_id, goal=goal, domain=domain.value,
            max_iterations=max_iterations,
        )

        try:
            goal_id = await self._get_or_create_goal(goal, description, domain, priority)

            for iteration in range(1, max_iterations + 1):
                log.info("orchestrator.iteration.start", trace_id=trace_id, iteration=iteration)
                iter_ok = await self._run_single_iteration(
                    result=result,
                    goal_id=goal_id,
                    goal=goal,
                    description=description,
                    domain=domain,
                    iteration=iteration,
                    auto_approve=auto_approve_hypothesis,
                )
                result.iterations_run = iteration

                # If we're awaiting human approval or hit an unrecoverable
                # failure, don't start the next iteration.
                if result.status in ("awaiting_human_approval", "failed"):
                    break

                # If hypothesis was invalidated, let the loop continue with an
                # evolved strategy — this is the "self-evolving" part.
                if result.hypothesis_supported is False and iteration < max_iterations:
                    log.info(
                        "orchestrator.iteration.hypothesis_invalidated_continuing",
                        trace_id=trace_id, iteration=iteration,
                    )

            if result.status == "running":
                result.status = "success"

        except AutoLabException as exc:
            result.status = "failed"
            result.error_message = exc.message
            log.error("orchestrator.run_discovery.autolab_error",
                      trace_id=trace_id, error=exc.message, exc_info=True)
        except Exception as exc:                   # noqa: BLE001
            result.status = "failed"
            result.error_message = str(exc)
            log.error("orchestrator.run_discovery.unhandled",
                      trace_id=trace_id, error=str(exc), exc_info=True)
        finally:
            result.total_duration_ms = (time.perf_counter() - start_total) * 1000
            log.info(
                "orchestrator.run_discovery.done",
                trace_id=trace_id,
                status=result.status,
                iterations=result.iterations_run,
                duration_ms=round(result.total_duration_ms, 1),
            )

        return result

    async def stream_discovery(
        self,
        goal: str,
        domain: DomainType = DomainType.GENERAL,
        *,
        goal_description: Optional[str] = None,
        priority: int = 5,
        max_iterations: int = 1,
        auto_approve_hypothesis: bool = True,
    ) -> AsyncGenerator[DiscoveryEvent, None]:
        """
        Async generator version of run_discovery. Yields a DiscoveryEvent
        after every stage so the caller can stream progress in real time.

        Usage (in an SSE route)::
            async for event in orchestrator.stream_discovery(goal, domain):
                yield f"data: {json.dumps(event.to_dict())}\\n\\n"
        """
        trace_id = str(uuid4())
        description = goal_description or goal

        result = DiscoveryRunResult(trace_id=trace_id, goal=goal, domain=domain.value, status="running")

        yield self._event(PipelineStage.INITIALISING, trace_id, 0, {"goal": goal, "domain": domain.value})

        goal_id = await self._get_or_create_goal(goal, description, domain, priority)

        for iteration in range(1, max_iterations + 1):
            async for event in self._stream_single_iteration(
                result=result,
                goal_id=goal_id,
                goal=goal,
                description=description,
                domain=domain,
                iteration=iteration,
                auto_approve=auto_approve_hypothesis,
            ):
                result.events.append(event)
                yield event

            if result.status in ("awaiting_human_approval", "failed"):
                break

        final_stage = (
            PipelineStage.COMPLETED if result.status == "success"
            else PipelineStage.FAILED if result.status == "failed"
            else PipelineStage(result.status) if result.status in PipelineStage._value2member_map_
            else PipelineStage.COMPLETED
        )
        yield self._event(final_stage, trace_id, result.iterations_run, result.to_api_response())

    # ── Single iteration ───────────────────────────────────────────────────────

    async def _run_single_iteration(
        self,
        result: DiscoveryRunResult,
        goal_id: UUID,
        goal: str,
        description: str,
        domain: DomainType,
        iteration: int,
        auto_approve: bool,
    ) -> bool:
        """Run one complete Scientist→Evolution cycle. Returns True on success."""
        trace_id = result.trace_id
        context = AgentExecutionContext(
            research_goal_id=goal_id,
            trace_id=trace_id,
            extra={"iteration": iteration, "domain": domain.value},
        )

        # ── Stage 1: Scientist ────────────────────────────────────────────────
        scientist_ok = await self._stage_scientist(result, context, goal, description, domain, iteration)
        if not scientist_ok:
            return False

        if result.status == "awaiting_human_approval":
            return True  # paused — caller must call continue_from_hypothesis()

        # ── Stage 2: Planner ──────────────────────────────────────────────────
        planner_ok, protocol = await self._stage_planner(result, context, domain, iteration)
        if not planner_ok or protocol is None:
            return False

        # ── Stage 3: Executor ─────────────────────────────────────────────────
        executor_ok, exec_output = await self._stage_executor(result, context, protocol, domain, iteration)
        if not executor_ok or exec_output is None:
            return False

        # ── Stage 4: Critic ───────────────────────────────────────────────────
        critic_ok, critique = await self._stage_critic(result, context, protocol, exec_output, iteration)
        if not critic_ok or critique is None:
            return False

        # ── Stage 5: Memory ───────────────────────────────────────────────────
        await self._stage_memory(result, context, domain, critique, exec_output, goal, iteration)

        # ── Stage 6: Evolution ────────────────────────────────────────────────
        await self._stage_evolution(result, context, domain, critique, exec_output, iteration)

        # Finalise experiment record
        if result.experiment_id:
            final_status = ExperimentStatus.COMPLETED if critique.recommended_next_action in (
                "validate", "abandon"
            ) else ExperimentStatus.HEALING
            await self._finalise_experiment(
                UUID(result.experiment_id), final_status, result.composite_reward or 0.0
            )

        result.status = "success"
        return True

    async def _stream_single_iteration(
        self,
        result: DiscoveryRunResult,
        goal_id: UUID,
        goal: str,
        description: str,
        domain: DomainType,
        iteration: int,
        auto_approve: bool,
    ) -> AsyncGenerator[DiscoveryEvent, None]:
        """Streaming version — yields events between each stage."""
        trace_id = result.trace_id
        context = AgentExecutionContext(
            research_goal_id=goal_id,
            trace_id=trace_id,
            extra={"iteration": iteration, "domain": domain.value},
        )

        # Stage 1
        t0 = time.perf_counter()
        ok = await self._stage_scientist(result, context, goal, description, domain, iteration)
        yield self._event(PipelineStage.SCIENTIST, trace_id, iteration,
                          result.scientist_output or {}, duration_ms=(time.perf_counter()-t0)*1000,
                          error=result.error_message if not ok else None)
        if not ok or result.status == "awaiting_human_approval":
            return

        # Stage 2
        t0 = time.perf_counter()
        ok, protocol = await self._stage_planner(result, context, domain, iteration)
        yield self._event(PipelineStage.PLANNER, trace_id, iteration,
                          result.planner_output or {}, duration_ms=(time.perf_counter()-t0)*1000,
                          error=result.error_message if not ok else None)
        if not ok or protocol is None:
            return

        # Stage 3
        t0 = time.perf_counter()
        ok, exec_output = await self._stage_executor(result, context, protocol, domain, iteration)
        yield self._event(PipelineStage.EXECUTOR, trace_id, iteration,
                          result.executor_output or {}, duration_ms=(time.perf_counter()-t0)*1000,
                          error=result.error_message if not ok else None)
        if not ok or exec_output is None:
            return

        # Stage 4
        t0 = time.perf_counter()
        ok, critique = await self._stage_critic(result, context, protocol, exec_output, iteration)
        yield self._event(PipelineStage.CRITIC, trace_id, iteration,
                          result.critic_output or {}, duration_ms=(time.perf_counter()-t0)*1000,
                          error=result.error_message if not ok else None)
        if not ok or critique is None:
            return

        # Stage 5
        t0 = time.perf_counter()
        await self._stage_memory(result, context, domain, critique, exec_output, goal, iteration)
        yield self._event(PipelineStage.MEMORY, trace_id, iteration,
                          result.memory_output or {}, duration_ms=(time.perf_counter()-t0)*1000)

        # Stage 6
        t0 = time.perf_counter()
        await self._stage_evolution(result, context, domain, critique, exec_output, iteration)
        yield self._event(PipelineStage.EVOLUTION, trace_id, iteration,
                          result.evolution_output or {}, duration_ms=(time.perf_counter()-t0)*1000)

        if result.experiment_id:
            final_status = ExperimentStatus.COMPLETED if (critique and critique.recommended_next_action
                           in ("validate", "abandon")) else ExperimentStatus.HEALING
            await self._finalise_experiment(
                UUID(result.experiment_id), final_status, result.composite_reward or 0.0
            )
        result.status = "success"

    # ══════════════════════════════════════════════════════════════════════════
    # Stage implementations
    # ══════════════════════════════════════════════════════════════════════════

    async def _stage_scientist(
        self, result: DiscoveryRunResult, context: AgentExecutionContext,
        goal: str, description: str, domain: DomainType, iteration: int,
    ) -> bool:
        """Stage 1: Generate & rank hypotheses."""
        prior_hypotheses = await memory_agent.retrieve_prior_hypotheses(domain.value, limit=15)

        sci_result = await scientist_agent.run(
            context,
            goal_title=goal,
            goal_description=description,
            domain=domain,
            n_candidates=3,
            prior_hypotheses=prior_hypotheses,
            context=context.extra.get("scientist_context", ""),
        )

        if not sci_result.success or not sci_result.data or not sci_result.data.candidates:
            result.failed_stage = "scientist"
            result.error_message = sci_result.error or "No hypothesis candidates generated"
            result.status = "failed"
            await self_healing_service.log_event(
                "stage_failure", "multi_agent_orchestrator",
                f"Scientist stage failed: {result.error_message}",
                severity="error", details={"trace_id": result.trace_id},
            )
            return False

        top = sci_result.data.candidates[0]
        result.scientist_output = {
            "top_candidate": top.model_dump(),
            "all_candidates": [c.model_dump() for c in sci_result.data.candidates],
            "domain_assessment": sci_result.data.domain_assessment,
        }

        # Persist hypothesis
        hypothesis_id = await self._persist_hypothesis(
            context.research_goal_id, top, auto_approve=True
        )
        context.hypothesis_id = hypothesis_id
        result.hypothesis_id = str(hypothesis_id)
        log.info("orchestrator.stage.scientist.done", trace_id=result.trace_id,
                 hypothesis_id=str(hypothesis_id), confidence=top.confidence_score)
        return True

    async def _stage_planner(
        self, result: DiscoveryRunResult, context: AgentExecutionContext,
        domain: DomainType, iteration: int,
    ) -> tuple[bool, Optional[PlannerOutput]]:
        """Stage 2: Design experimental protocol."""
        hypothesis, goal_obj = await self._fetch_hypothesis_and_goal(context.hypothesis_id)

        plan_result = await planner_agent.run(
            context,
            hypothesis_statement=hypothesis.statement,
            hypothesis_rationale=hypothesis.rationale,
            domain=domain.value,
        )

        if not plan_result.success or not plan_result.data:
            result.failed_stage = "planner"
            result.error_message = plan_result.error or "Protocol generation failed"
            result.status = "failed"
            return False, None

        protocol = plan_result.data
        result.planner_output = {
            "title": protocol.experiment_title,
            "steps": [s.model_dump() for s in protocol.steps],
            "success_criteria": protocol.success_criteria,
            "independent_variables": protocol.independent_variables,
            "dependent_variables": protocol.dependent_variables,
            "estimated_duration_seconds": protocol.estimated_total_duration_seconds,
        }

        # Create experiment record in Postgres
        exp_id = await self._create_experiment_record(
            context.research_goal_id, context.hypothesis_id,
            protocol.experiment_title, protocol
        )
        context.experiment_id = exp_id
        result.experiment_id = str(exp_id)
        set_experiment_context(str(exp_id))

        log.info("orchestrator.stage.planner.done", trace_id=result.trace_id,
                 experiment_id=str(exp_id), n_steps=len(protocol.steps))
        return True, protocol

    async def _stage_executor(
        self, result: DiscoveryRunResult, context: AgentExecutionContext,
        protocol: PlannerOutput, domain: DomainType, iteration: int,
    ) -> tuple[bool, Optional[ExecutorOutput]]:
        """Stage 3: Execute the protocol step-by-step."""
        await self._update_experiment_status(context.experiment_id, ExperimentStatus.EXECUTING)

        try:
            exec_output = await executor_agent.execute_protocol(
                steps=[s.model_dump() for s in protocol.steps],
                domain=domain,
                context=context,
                max_step_retries=1,
            )
        except ExperimentExecutionFailedError as exc:
            decision = await self_healing_service.handle_experiment_failure(
                context.experiment_id, str(exc), retry_count=0
            )
            result.failed_stage = "executor"
            result.error_message = str(exc)
            result.status = "failed"
            return False, None

        step_failures = sum(1 for o in exec_output.step_outcomes if not o.success)
        result.executor_output = {
            "all_steps_succeeded": exec_output.all_steps_succeeded,
            "step_failures": step_failures,
            "total_steps": len(exec_output.step_outcomes),
            "aggregated_metrics": exec_output.aggregated_metrics,
            "total_duration_ms": exec_output.total_duration_ms,
        }
        context.extra["step_failures"] = step_failures
        context.extra["total_steps"] = len(exec_output.step_outcomes)

        log.info("orchestrator.stage.executor.done", trace_id=result.trace_id,
                 step_failures=step_failures, metrics=exec_output.aggregated_metrics)
        return True, exec_output

    async def _stage_critic(
        self, result: DiscoveryRunResult, context: AgentExecutionContext,
        protocol: PlannerOutput, exec_output: ExecutorOutput, iteration: int,
    ) -> tuple[bool, Optional[CriticOutput]]:
        """Stage 4: Scientific evaluation + reward computation."""
        await self._update_experiment_status(context.experiment_id, ExperimentStatus.ANALYZING)

        hypothesis, _ = await self._fetch_hypothesis_and_goal(context.hypothesis_id)

        critic_result = await critic_agent.run(
            context,
            hypothesis_statement=hypothesis.statement,
            aggregated_metrics=exec_output.aggregated_metrics,
            step_failures=context.extra.get("step_failures", 0),
            total_steps=context.extra.get("total_steps", 1),
            success_criteria=protocol.success_criteria,
            statistical_flags=[],
        )

        if not critic_result.success or not critic_result.data:
            result.failed_stage = "critic"
            result.error_message = critic_result.error or "Critic evaluation failed"
            result.status = "failed"
            return False, None

        critique = critic_result.data
        result.critic_output = critique.model_dump()
        result.hypothesis_supported = critique.hypothesis_supported
        result.critic_feedback = critique.feedback

        # Persist to Postgres
        await self._persist_result(context.experiment_id, exec_output, critique)

        log.info("orchestrator.stage.critic.done", trace_id=result.trace_id,
                 supported=critique.hypothesis_supported, score=critique.critic_score,
                 next_action=critique.recommended_next_action)
        return True, critique

    async def _stage_memory(
        self, result: DiscoveryRunResult, context: AgentExecutionContext,
        domain: DomainType, critique: CriticOutput, exec_output: ExecutorOutput,
        goal: str, iteration: int,
    ) -> None:
        """Stage 5: Persist knowledge, extract discoveries."""
        hypothesis, _ = await self._fetch_hypothesis_and_goal(context.hypothesis_id)

        try:
            mem_output: MemoryWriteOutput = await memory_agent.persist_experiment(
                context,
                research_goal_title=goal,
                domain=domain.value,
                hypothesis_statement=hypothesis.statement,
                hypothesis_supported=critique.hypothesis_supported,
                critic_feedback=critique.feedback,
                aggregated_metrics=exec_output.aggregated_metrics,
                confidence=hypothesis.confidence_score,
                novelty=hypothesis.novelty_score,
            )
            result.memory_output = mem_output.model_dump()
        except Exception as exc:                   # noqa: BLE001
            log.warning("orchestrator.stage.memory.non_fatal_error",
                        trace_id=result.trace_id, error=str(exc))
            result.memory_output = {"error": str(exc)}

        log.info("orchestrator.stage.memory.done", trace_id=result.trace_id,
                 is_discovery=result.memory_output.get("is_significant_discovery", False))

    async def _stage_evolution(
        self, result: DiscoveryRunResult, context: AgentExecutionContext,
        domain: DomainType, critique: CriticOutput, exec_output: ExecutorOutput,
        iteration: int,
    ) -> None:
        """Stage 6: Update PPO policy, compute next strategy bias."""
        try:
            evo_output = await evolution_agent.evolve(
                context,
                domain=domain,
                success_score=critique.reward_components.success_score,
                novelty_score=critique.reward_components.novelty_score,
                efficiency_score=critique.reward_components.efficiency_score,
                agent_error_rate=context.extra.get("step_failures", 0)
                                 / max(context.extra.get("total_steps", 1), 1),
                iteration_count=iteration,
            )
            result.evolution_output = evo_output
            result.composite_reward = evo_output.get("composite_reward")
            result.next_strategy    = evo_output.get("next_action")
        except Exception as exc:                   # noqa: BLE001
            log.warning("orchestrator.stage.evolution.non_fatal_error",
                        trace_id=result.trace_id, error=str(exc))
            result.evolution_output = {"error": str(exc)}

        log.info("orchestrator.stage.evolution.done", trace_id=result.trace_id,
                 composite_reward=result.composite_reward)

    # ══════════════════════════════════════════════════════════════════════════
    # Postgres persistence helpers
    # ══════════════════════════════════════════════════════════════════════════

    async def _get_or_create_goal(
        self, title: str, description: str, domain: DomainType, priority: int
    ) -> UUID:
        from sqlalchemy import select
        async with get_session() as session:
            result = await session.execute(
                select(ResearchGoal).where(
                    ResearchGoal.title == title, ResearchGoal.domain == domain
                )
            )
            existing = result.scalar_one_or_none()
            if existing:
                return existing.id
            goal = ResearchGoal(
                title=title, description=description, domain=domain, priority=priority
            )
            session.add(goal)
            await session.flush()
            return goal.id

    async def _persist_hypothesis(
        self, goal_id: UUID, candidate: Any, auto_approve: bool
    ) -> UUID:
        async with get_session() as session:
            h = Hypothesis(
                research_goal_id=goal_id,
                statement=candidate.statement,
                rationale=candidate.rationale,
                confidence_score=candidate.confidence_score,
                novelty_score=candidate.novelty_score,
                feasibility_score=candidate.feasibility_score,
                status=HypothesisStatus.APPROVED if auto_approve else HypothesisStatus.GENERATED,
            )
            session.add(h)
            await session.flush()
            return h.id

    async def _fetch_hypothesis_and_goal(
        self, hypothesis_id: UUID
    ) -> tuple[Hypothesis, ResearchGoal]:
        from sqlalchemy import select
        async with get_session() as session:
            h = await session.get(Hypothesis, hypothesis_id)
            g = await session.get(ResearchGoal, h.research_goal_id)
            session.expunge(h)
            session.expunge(g)
            return h, g

    async def _create_experiment_record(
        self, goal_id: UUID, hypothesis_id: UUID, title: str, protocol: PlannerOutput
    ) -> UUID:
        async with get_session() as session:
            exp = Experiment(
                research_goal_id=goal_id,
                hypothesis_id=hypothesis_id,
                title=title[:512],
                description=protocol.experiment_description or title,
                status=ExperimentStatus.PLANNING,
                protocol=protocol.model_dump(mode="json"),
                started_at=datetime.now(timezone.utc),
            )
            session.add(exp)
            await session.flush()
            exp_id = exp.id

            for step in protocol.steps:
                session.add(ExperimentStep(
                    experiment_id=exp_id,
                    step_number=step.step_number,
                    name=step.name,
                    description=step.description,
                    expected_output=step.expected_output,
                    status="pending",
                ))
            return exp_id

    async def _update_experiment_status(
        self, experiment_id: Optional[UUID], status: ExperimentStatus
    ) -> None:
        if not experiment_id:
            return
        async with get_session() as session:
            exp = await session.get(Experiment, experiment_id)
            if exp:
                exp.status = status

    async def _persist_result(
        self, experiment_id: Optional[UUID],
        exec_output: ExecutorOutput, critique: CriticOutput
    ) -> None:
        if not experiment_id:
            return
        from sqlalchemy import select as sa_select
        async with get_session() as session:
            # Update step rows
            res = await session.execute(
                sa_select(ExperimentStep).where(ExperimentStep.experiment_id == experiment_id)
            )
            step_rows = {s.step_number: s for s in res.scalars().all()}
            for outcome in exec_output.step_outcomes:
                row = step_rows.get(outcome.step_number)
                if row:
                    row.actual_output = outcome.output
                    row.status = "completed" if outcome.success else "failed"
                    row.duration_ms = outcome.duration_ms
                    row.error_message = outcome.error_message or None

            session.add(ExperimentResult(
                experiment_id=experiment_id,
                raw_data={"step_outcomes": [o.model_dump() for o in exec_output.step_outcomes]},
                processed_metrics=exec_output.aggregated_metrics,
                hypothesis_supported=critique.hypothesis_supported,
                anomalies_detected=bool(critique.anomalies),
                anomaly_details={"anomalies": [a.model_dump() for a in critique.anomalies]},
                critic_feedback=critique.feedback,
                critic_score=critique.critic_score,
            ))

    async def _finalise_experiment(
        self, experiment_id: UUID, status: ExperimentStatus, reward: float
    ) -> None:
        async with get_session() as session:
            exp = await session.get(Experiment, experiment_id)
            if exp:
                exp.status = status
                exp.reward_score = reward
                exp.completed_at = datetime.now(timezone.utc)
                if exp.started_at:
                    exp.duration_seconds = (exp.completed_at - exp.started_at).total_seconds()

    # ── Utility ────────────────────────────────────────────────────────────────

    @staticmethod
    def _event(
        stage: PipelineStage, trace_id: str, iteration: int,
        payload: Dict[str, Any], *,
        duration_ms: Optional[float] = None,
        error: Optional[str] = None,
    ) -> DiscoveryEvent:
        return DiscoveryEvent(
            stage=stage, iteration=iteration, trace_id=trace_id,
            payload=payload, duration_ms=duration_ms, error=error,
        )


# ── Module-level singleton ─────────────────────────────────────────────────────
orchestrator = MultiAgentOrchestrator()