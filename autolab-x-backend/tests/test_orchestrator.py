"""
AutoLab-X :: Tests — Multi-Agent Orchestrator (Phase 2 Core)
End-to-end orchestration tests with all agents mocked at the service boundary.
Validates the full Scientist → Planner → Executor → Critic → Memory → Evolution
pipeline runs correctly, handles failures, and emits the right events.
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from app.agents.base_agent import AgentResult
from app.agents.critic_agent import CriticOutput, RewardComponents
from app.agents.evolution_agent import EvolutionRationale
from app.agents.executor_agent import ExecutorOutput, StepOutcome
from app.agents.memory_agent import MemoryWriteOutput
from app.agents.planner_agent import PlannedStep, PlannerOutput
from app.agents.scientist_agent import HypothesisCandidate, ScientistOutput
from app.database.models import DomainType, ExperimentStatus
from app.workflows.multi_agent_orchestrator import (
    DiscoveryRunResult,
    MultiAgentOrchestrator,
    PipelineStage,
)


# ── Helper: build canonical mock agent results ─────────────────────────────────

def make_scientist_result(success=True):
    if not success:
        return AgentResult(success=False, error="LLM timeout")
    return AgentResult(
        success=True,
        data=ScientistOutput(
            candidates=[
                HypothesisCandidate(
                    statement="Graphene oxide increases LiFePO4 energy density by 25%.",
                    rationale="High electron conductivity reduces internal resistance.",
                    confidence_score=0.78, novelty_score=0.85, feasibility_score=0.70,
                )
            ],
            domain_assessment="Material science is a high-impact domain.",
        ),
    )


def make_planner_result(success=True):
    if not success:
        return AgentResult(success=False, error="Protocol generation failed")
    return AgentResult(
        success=True,
        data=PlannerOutput(
            experiment_title="Graphene Oxide Cathode Study",
            experiment_description="Test graphene at 5 wt% in LiFePO4",
            steps=[
                PlannedStep(step_number=1, name="Prepare", description="Mix",
                            action_type="prepare_material", expected_output="Powder",
                            estimated_duration_seconds=60.0),
                PlannedStep(step_number=2, name="Simulate", description="Run",
                            action_type="run_simulation", expected_output="Curve",
                            estimated_duration_seconds=120.0),
            ],
            success_criteria="Energy > 300 Wh/kg",
            independent_variables=["graphene_wt_pct"],
            dependent_variables=["energy_density"],
        ),
    )


def make_executor_output(all_succeed=True):
    outcomes = [
        StepOutcome(step_number=1, name="Prepare", action_type="prepare_material",
                    success=True, output={"status": "prepared"}, duration_ms=60.0),
        StepOutcome(step_number=2, name="Simulate", action_type="run_simulation",
                    success=all_succeed,
                    output={"energy_density": 350.0} if all_succeed else {},
                    duration_ms=120.0,
                    error_message="" if all_succeed else "Simulation crashed"),
    ]
    return ExecutorOutput(
        step_outcomes=outcomes,
        all_steps_succeeded=all_succeed,
        total_duration_ms=180.0,
        aggregated_metrics={"energy_density": 350.0} if all_succeed else {},
    )


def make_critic_result(supported=True):
    return AgentResult(
        success=True,
        data=CriticOutput(
            hypothesis_supported=supported,
            confidence=0.82,
            critic_score=7.8,
            reward_components=RewardComponents(
                success_score=8.5, novelty_score=6.0, efficiency_score=7.2
            ),
            feedback="Results support the hypothesis." if supported else "Insufficient evidence.",
            anomalies=[],
            recommended_next_action="validate" if supported else "retry",
        ),
    )


def make_memory_output():
    return MemoryWriteOutput(
        is_significant_discovery=True,
        discovery_summary="Graphene oxide boosts energy density by ~23%.",
        significance_score=0.82,
        tags=["graphene", "energy"],
    )


def make_evolution_output():
    return {
        "composite_reward": 0.42,
        "next_action": {"novelty_bias": 0.3, "risk_tolerance": 0.1},
        "training_metrics": None,
        "rationale": {"strategy_summary": "Increasing novelty focus.", "what_changed": ""},
        "replay_buffer_size": 1,
    }


# ── Shared mock patch context manager ─────────────────────────────────────────

def _patch_all_stages(
    scientist_result=None, planner_result=None,
    executor_output=None, critic_result=None,
    memory_ok=True, evolution_ok=True,
):
    patches = [
        patch("app.workflows.multi_agent_orchestrator.scientist_agent.run",
              new_callable=AsyncMock, return_value=scientist_result or make_scientist_result()),
        patch("app.workflows.multi_agent_orchestrator.planner_agent.run",
              new_callable=AsyncMock, return_value=planner_result or make_planner_result()),
        patch("app.workflows.multi_agent_orchestrator.executor_agent.execute_protocol",
              new_callable=AsyncMock, return_value=executor_output or make_executor_output()),
        patch("app.workflows.multi_agent_orchestrator.critic_agent.run",
              new_callable=AsyncMock, return_value=critic_result or make_critic_result()),
        patch("app.workflows.multi_agent_orchestrator.memory_agent.persist_experiment",
              new_callable=AsyncMock, return_value=make_memory_output()),
        patch("app.workflows.multi_agent_orchestrator.memory_agent.retrieve_prior_hypotheses",
              new_callable=AsyncMock, return_value=[]),
        patch("app.workflows.multi_agent_orchestrator.evolution_agent.evolve",
              new_callable=AsyncMock, return_value=make_evolution_output()),
        patch("app.workflows.multi_agent_orchestrator.self_healing_service"),
        patch("app.workflows.multi_agent_orchestrator.get_session"),
    ]
    return patches


# ── Tests ─────────────────────────────────────────────────────────────────────

class TestMultiAgentOrchestrator:

    def _build_mock_session(self):
        mock_session = AsyncMock()
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)

        mock_scalar = MagicMock()
        mock_scalar.scalar_one_or_none = MagicMock(return_value=None)
        mock_scalar.scalars = MagicMock(return_value=MagicMock(all=MagicMock(return_value=[])))
        mock_session.execute = AsyncMock(return_value=mock_scalar)
        mock_session.flush = AsyncMock()
        mock_session.commit = AsyncMock()

        # Mock session.get for hypothesis + goal fetches
        goal = MagicMock()
        goal.id = uuid4()
        goal.title = "Battery Research"
        goal.domain = DomainType.MATERIAL_SCIENCE
        hyp = MagicMock()
        hyp.id = uuid4()
        hyp.research_goal_id = goal.id
        hyp.statement = "Graphene oxide increases energy density."
        hyp.rationale = "High conductivity."
        hyp.confidence_score = 0.78
        hyp.novelty_score = 0.85
        hyp.feasibility_score = 0.70

        async def fake_get(model, pk, **kw):
            from app.database.models import ResearchGoal, Hypothesis, Experiment
            if model is ResearchGoal:
                return goal
            if model is Hypothesis:
                return hyp
            if model is Experiment:
                exp = MagicMock()
                exp.id = uuid4()
                exp.started_at = None
                exp.completed_at = None
                return exp
            return None

        mock_session.get = AsyncMock(side_effect=fake_get)
        mock_session.add = MagicMock()
        mock_session.expunge = MagicMock()
        return mock_session

    @pytest.mark.asyncio
    async def test_run_discovery_success_full_pipeline(self):
        """Happy path: all 6 stages succeed."""
        orch = MultiAgentOrchestrator()
        mock_session = self._build_mock_session()

        with patch("app.workflows.multi_agent_orchestrator.get_session", return_value=mock_session), \
             patch("app.workflows.multi_agent_orchestrator.scientist_agent.run",
                   new_callable=AsyncMock, return_value=make_scientist_result()), \
             patch("app.workflows.multi_agent_orchestrator.planner_agent.run",
                   new_callable=AsyncMock, return_value=make_planner_result()), \
             patch("app.workflows.multi_agent_orchestrator.executor_agent.execute_protocol",
                   new_callable=AsyncMock, return_value=make_executor_output()), \
             patch("app.workflows.multi_agent_orchestrator.critic_agent.run",
                   new_callable=AsyncMock, return_value=make_critic_result()), \
             patch("app.workflows.multi_agent_orchestrator.memory_agent.persist_experiment",
                   new_callable=AsyncMock, return_value=make_memory_output()), \
             patch("app.workflows.multi_agent_orchestrator.memory_agent.retrieve_prior_hypotheses",
                   new_callable=AsyncMock, return_value=[]), \
             patch("app.workflows.multi_agent_orchestrator.evolution_agent.evolve",
                   new_callable=AsyncMock, return_value=make_evolution_output()), \
             patch("app.workflows.multi_agent_orchestrator.self_healing_service"):

            result = await orch.run_discovery(
                goal="Find better battery material",
                domain=DomainType.MATERIAL_SCIENCE,
                max_iterations=1,
            )

        assert result.status == "success"
        assert result.iterations_run == 1
        assert result.hypothesis_supported is True
        assert result.composite_reward == pytest.approx(0.42)
        assert result.scientist_output is not None
        assert result.planner_output is not None
        assert result.executor_output is not None
        assert result.critic_output is not None
        assert result.memory_output is not None
        assert result.evolution_output is not None

    @pytest.mark.asyncio
    async def test_run_discovery_scientist_failure_returns_failed(self):
        """Scientist failure → status=failed, failed_stage=scientist."""
        orch = MultiAgentOrchestrator()
        mock_session = self._build_mock_session()

        with patch("app.workflows.multi_agent_orchestrator.get_session", return_value=mock_session), \
             patch("app.workflows.multi_agent_orchestrator.scientist_agent.run",
                   new_callable=AsyncMock, return_value=make_scientist_result(success=False)), \
             patch("app.workflows.multi_agent_orchestrator.memory_agent.retrieve_prior_hypotheses",
                   new_callable=AsyncMock, return_value=[]), \
             patch("app.workflows.multi_agent_orchestrator.self_healing_service"):

            result = await orch.run_discovery(
                goal="Test goal", domain=DomainType.GENERAL, max_iterations=1
            )

        assert result.status == "failed"
        assert result.failed_stage == "scientist"
        assert result.error_message is not None

    @pytest.mark.asyncio
    async def test_run_discovery_planner_failure(self):
        orch = MultiAgentOrchestrator()
        mock_session = self._build_mock_session()

        with patch("app.workflows.multi_agent_orchestrator.get_session", return_value=mock_session), \
             patch("app.workflows.multi_agent_orchestrator.scientist_agent.run",
                   new_callable=AsyncMock, return_value=make_scientist_result()), \
             patch("app.workflows.multi_agent_orchestrator.planner_agent.run",
                   new_callable=AsyncMock, return_value=make_planner_result(success=False)), \
             patch("app.workflows.multi_agent_orchestrator.memory_agent.retrieve_prior_hypotheses",
                   new_callable=AsyncMock, return_value=[]), \
             patch("app.workflows.multi_agent_orchestrator.self_healing_service"):

            result = await orch.run_discovery(
                goal="Test goal", domain=DomainType.GENERAL, max_iterations=1
            )

        assert result.status == "failed"
        assert result.failed_stage == "planner"

    @pytest.mark.asyncio
    async def test_to_api_response_contains_required_keys(self):
        orch = MultiAgentOrchestrator()
        mock_session = self._build_mock_session()

        with patch("app.workflows.multi_agent_orchestrator.get_session", return_value=mock_session), \
             patch("app.workflows.multi_agent_orchestrator.scientist_agent.run",
                   new_callable=AsyncMock, return_value=make_scientist_result()), \
             patch("app.workflows.multi_agent_orchestrator.planner_agent.run",
                   new_callable=AsyncMock, return_value=make_planner_result()), \
             patch("app.workflows.multi_agent_orchestrator.executor_agent.execute_protocol",
                   new_callable=AsyncMock, return_value=make_executor_output()), \
             patch("app.workflows.multi_agent_orchestrator.critic_agent.run",
                   new_callable=AsyncMock, return_value=make_critic_result()), \
             patch("app.workflows.multi_agent_orchestrator.memory_agent.persist_experiment",
                   new_callable=AsyncMock, return_value=make_memory_output()), \
             patch("app.workflows.multi_agent_orchestrator.memory_agent.retrieve_prior_hypotheses",
                   new_callable=AsyncMock, return_value=[]), \
             patch("app.workflows.multi_agent_orchestrator.evolution_agent.evolve",
                   new_callable=AsyncMock, return_value=make_evolution_output()), \
             patch("app.workflows.multi_agent_orchestrator.self_healing_service"):

            result = await orch.run_discovery("Goal", DomainType.MATERIAL_SCIENCE)

        api_resp = result.to_api_response()
        required_keys = [
            "trace_id", "goal", "domain", "status", "iterations_run",
            "hypothesis_supported", "composite_reward", "critic_feedback",
            "total_duration_ms", "event_count",
        ]
        for key in required_keys:
            assert key in api_resp, f"Missing key in API response: {key}"

    @pytest.mark.asyncio
    async def test_stream_discovery_emits_events(self):
        """Streaming version must emit at least 6 stage events + 1 final."""
        orch = MultiAgentOrchestrator()
        mock_session = self._build_mock_session()
        events = []

        with patch("app.workflows.multi_agent_orchestrator.get_session", return_value=mock_session), \
             patch("app.workflows.multi_agent_orchestrator.scientist_agent.run",
                   new_callable=AsyncMock, return_value=make_scientist_result()), \
             patch("app.workflows.multi_agent_orchestrator.planner_agent.run",
                   new_callable=AsyncMock, return_value=make_planner_result()), \
             patch("app.workflows.multi_agent_orchestrator.executor_agent.execute_protocol",
                   new_callable=AsyncMock, return_value=make_executor_output()), \
             patch("app.workflows.multi_agent_orchestrator.critic_agent.run",
                   new_callable=AsyncMock, return_value=make_critic_result()), \
             patch("app.workflows.multi_agent_orchestrator.memory_agent.persist_experiment",
                   new_callable=AsyncMock, return_value=make_memory_output()), \
             patch("app.workflows.multi_agent_orchestrator.memory_agent.retrieve_prior_hypotheses",
                   new_callable=AsyncMock, return_value=[]), \
             patch("app.workflows.multi_agent_orchestrator.evolution_agent.evolve",
                   new_callable=AsyncMock, return_value=make_evolution_output()), \
             patch("app.workflows.multi_agent_orchestrator.self_healing_service"):

            async for event in orch.stream_discovery(
                goal="Battery research", domain=DomainType.MATERIAL_SCIENCE
            ):
                events.append(event)

        stages = [e.stage for e in events]
        assert PipelineStage.INITIALISING in stages
        assert PipelineStage.SCIENTIST in stages
        assert PipelineStage.PLANNER in stages
        assert PipelineStage.EXECUTOR in stages
        assert PipelineStage.CRITIC in stages
        assert PipelineStage.MEMORY in stages
        assert PipelineStage.EVOLUTION in stages
        assert PipelineStage.COMPLETED in stages
        assert len(events) >= 8   # init + 6 stages + completed

    def test_discovery_run_result_defaults(self):
        r = DiscoveryRunResult(trace_id="t1", goal="G", domain="general", status="running")
        assert r.iterations_run == 0
        assert r.events == []
        assert r.total_duration_ms == 0.0
        assert r.hypothesis_supported is None

    def test_discovery_event_to_dict(self):
        from app.workflows.multi_agent_orchestrator import DiscoveryEvent
        e = DiscoveryEvent(stage=PipelineStage.SCIENTIST, iteration=1,
                           trace_id="t1", payload={"key": "val"})
        d = e.to_dict()
        assert d["stage"] == "scientist"
        assert d["payload"]["key"] == "val"
        assert "timestamp" in d