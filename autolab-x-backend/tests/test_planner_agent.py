"""
AutoLab-X :: Tests — Planner Agent
Tests protocol generation, step ordering, duration summation, and schema validation.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from app.agents.planner_agent import PlannedStep, PlannerAgent, PlannerOutput
from app.database.models import DomainType


# ── Unit: schema validation ────────────────────────────────────────────────────

def test_planned_step_defaults():
    step = PlannedStep(
        step_number=1, name="Prepare", description="Mix reagents",
        action_type="prepare_material", expected_output="Homogeneous mixture",
    )
    assert step.safety_notes == ""
    assert step.estimated_duration_seconds == 60.0
    assert step.parameters == {}


def test_planner_output_success_criteria_required():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        PlannerOutput(
            experiment_title="T",
            experiment_description="D",
            steps=[],
            # success_criteria missing → required field
        )


def test_planner_output_all_fields():
    out = PlannerOutput(
        experiment_title="Graphene Study",
        experiment_description="Test graphene cathodes",
        steps=[
            PlannedStep(step_number=1, name="Prepare", description="Mix",
                        action_type="prepare_material", expected_output="Powder"),
        ],
        success_criteria="Energy > 300 Wh/kg",
        independent_variables=["graphene_pct"],
        dependent_variables=["energy_density"],
    )
    assert out.experiment_title == "Graphene Study"
    assert len(out.steps) == 1


# ── Unit: prompt construction ──────────────────────────────────────────────────

def test_build_prompt_contains_hypothesis():
    agent = PlannerAgent()
    from app.agents.base_agent import AgentExecutionContext
    ctx = AgentExecutionContext(trace_id="plan-t1")
    sys_p, user_p = agent.build_prompt(
        ctx,
        hypothesis_statement="Graphene improves energy density.",
        hypothesis_rationale="High electron mobility reduces resistance.",
        domain="material_science",
        available_methods=["computational_simulation"],
    )
    assert "Graphene improves energy density." in user_p
    assert "material_science" in user_p
    assert "computational_simulation" in user_p


def test_build_prompt_system_has_planner_instruction():
    agent = PlannerAgent()
    from app.agents.base_agent import AgentExecutionContext
    ctx = AgentExecutionContext(trace_id="plan-t2")
    sys_p, _ = agent.build_prompt(
        ctx,
        hypothesis_statement="H",
        hypothesis_rationale="R",
        domain="general",
    )
    assert "Planner Agent" in sys_p
    assert "protocol" in sys_p.lower()


# ── Unit: post_process — step re-numbering & duration sum ─────────────────────

@pytest.mark.asyncio
async def test_post_process_renumbers_steps():
    agent = PlannerAgent()
    from app.agents.base_agent import AgentExecutionContext
    ctx = AgentExecutionContext(trace_id="plan-t3")

    parsed = PlannerOutput(
        experiment_title="T",
        experiment_description="D",
        steps=[
            PlannedStep(step_number=99, name="S1", description="D1",
                        action_type="prepare_material", expected_output="E1",
                        estimated_duration_seconds=100.0),
            PlannedStep(step_number=100, name="S2", description="D2",
                        action_type="measure", expected_output="E2",
                        estimated_duration_seconds=50.0),
        ],
        success_criteria="SC",
    )
    result = await agent.post_process(parsed, ctx)
    assert result.steps[0].step_number == 1
    assert result.steps[1].step_number == 2
    assert result.estimated_total_duration_seconds == pytest.approx(150.0)


@pytest.mark.asyncio
async def test_post_process_logs_warning_on_empty_steps():
    """Empty protocol should not raise — just log a warning."""
    agent = PlannerAgent()
    from app.agents.base_agent import AgentExecutionContext
    ctx = AgentExecutionContext(trace_id="plan-t4")
    parsed = PlannerOutput(experiment_title="T", experiment_description="D",
                           steps=[], success_criteria="SC")
    result = await agent.post_process(parsed, ctx)
    assert result.estimated_total_duration_seconds == pytest.approx(0.0)


# ── Integration: run() with mock LLM ─────────────────────────────────────────

@pytest.mark.asyncio
async def test_planner_run_success(mock_llm, sample_context):
    agent = PlannerAgent(llm=mock_llm)

    with patch("app.agents.base_agent.get_session") as mock_gs:
        mock_session = AsyncMock()
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)
        mock_session.execute = AsyncMock(return_value=AsyncMock(
            scalar_one_or_none=AsyncMock(return_value=None)))
        mock_session.flush = AsyncMock()
        mock_session.add = lambda x: None
        mock_gs.return_value = mock_session

        result = await agent.run(
            sample_context,
            hypothesis_statement="Graphene oxide increases energy density.",
            hypothesis_rationale="High electron mobility.",
            domain="material_science",
        )

    assert result.success is True
    assert result.data is not None
    assert len(result.data.steps) >= 1
    assert result.data.success_criteria != ""
    # Steps must be sequentially numbered (post_process was called)
    for i, step in enumerate(result.data.steps, start=1):
        assert step.step_number == i


@pytest.mark.asyncio
async def test_planner_run_invalid_json(sample_context):
    bad_llm = AsyncMock()
    bad_llm.complete_json = AsyncMock(return_value="{not-json-at-all")
    agent = PlannerAgent(llm=bad_llm)

    with patch("app.agents.base_agent.get_session") as mock_gs:
        mock_session = AsyncMock()
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)
        mock_session.execute = AsyncMock(return_value=AsyncMock(
            scalar_one_or_none=AsyncMock(return_value=None)))
        mock_session.flush = AsyncMock()
        mock_session.add = lambda x: None
        mock_gs.return_value = mock_session

        result = await agent.run(
            sample_context,
            hypothesis_statement="H",
            hypothesis_rationale="R",
            domain="general",
        )

    assert result.success is False


def test_planner_capabilities():
    agent = PlannerAgent()
    caps = agent.capabilities()
    assert "experiment_design" in caps
    assert "protocol_generation" in caps