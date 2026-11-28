"""
AutoLab-X :: Tests — Executor Agent + Virtual Lab Backend
Tests step execution, partial failure tolerance, metric aggregation,
and the virtual lab simulation model.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.agents.executor_agent import ExecutorAgent, ExecutorOutput, StepOutcome
from app.database.models import DomainType
from app.services.experiment_service import (
    ExperimentExecutionService,
    StepExecutionResult,
    VirtualLabBackend,
)


# ── Unit: VirtualLabBackend ────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_virtual_lab_prepare_material():
    backend = VirtualLabBackend()
    result = await backend.execute_step(
        "prepare_material", {"reagent": "LiFePO4", "amount_g": 5},
        DomainType.MATERIAL_SCIENCE
    )
    assert result.success is True
    assert "status" in result.output
    assert result.output["status"] == "prepared"


@pytest.mark.asyncio
async def test_virtual_lab_run_simulation_returns_domain_metrics():
    backend = VirtualLabBackend()
    result = await backend.execute_step(
        "run_simulation", {"temperature_C": 25},
        DomainType.MATERIAL_SCIENCE
    )
    assert result.success is True
    # Material science domain should return energy_density, stability, conductivity
    assert "energy_density" in result.output
    assert result.output["energy_density"] > 0


@pytest.mark.asyncio
async def test_virtual_lab_measure():
    backend = VirtualLabBackend()
    result = await backend.execute_step(
        "measure", {"metric": "yield_pct"},
        DomainType.ORGANIC_SYNTHESIS
    )
    assert result.success is True
    assert "yield_pct" in result.output
    assert 0 < result.output["yield_pct"] < 200   # sanity bounds


@pytest.mark.asyncio
async def test_virtual_lab_unknown_action():
    backend = VirtualLabBackend()
    result = await backend.execute_step(
        "unknown_future_action", {}, DomainType.GENERAL
    )
    assert result.success is True   # degrades gracefully
    assert "status" in result.output


@pytest.mark.asyncio
async def test_virtual_lab_parameter_modifier_effect():
    """Larger parameter values should nudge results — not crash."""
    backend = VirtualLabBackend()
    results = []
    for intensity in [0, 50, 200]:
        r = await backend.execute_step(
            "run_simulation", {"intensity": intensity}, DomainType.DRUG_DISCOVERY
        )
        assert r.success
        results.append(r)
    # All should succeed; we just verify it doesn't throw or return negative values
    for r in results:
        for val in r.output.values():
            if isinstance(val, float):
                assert val >= 0.0


# ── Unit: ExperimentExecutionService facade ───────────────────────────────────

@pytest.mark.asyncio
async def test_execution_service_delegates_to_backend():
    mock_backend = MagicMock()
    mock_backend.execute_step = AsyncMock(return_value=StepExecutionResult(
        success=True, output={"energy_density": 350.0}, duration_ms=120.0
    ))
    svc = ExperimentExecutionService(backend=mock_backend)
    result = await svc.run_step("run_simulation", {}, DomainType.MATERIAL_SCIENCE)
    assert result.success
    assert result.output["energy_density"] == 350.0
    mock_backend.execute_step.assert_called_once()


def test_execution_service_can_swap_backend():
    svc = ExperimentExecutionService()
    new_backend = VirtualLabBackend()
    svc.set_backend(new_backend)
    assert svc.backend is new_backend


# ── Unit: StepOutcome schema ──────────────────────────────────────────────────

def test_step_outcome_defaults():
    o = StepOutcome(step_number=1, name="Test", action_type="measure",
                    success=True, output={"val": 42}, duration_ms=55.0)
    assert o.error_message == ""


# ── Integration: ExecutorAgent.execute_protocol ───────────────────────────────

@pytest.mark.asyncio
async def test_execute_protocol_all_succeed(sample_context):
    agent = ExecutorAgent()
    steps = [
        {"step_number": 1, "name": "Prepare",  "action_type": "prepare_material", "parameters": {}},
        {"step_number": 2, "name": "Simulate", "action_type": "run_simulation",   "parameters": {"intensity": 10}},
        {"step_number": 3, "name": "Measure",  "action_type": "measure",          "parameters": {}},
    ]

    with patch("app.agents.executor_agent.experiment_execution_service") as mock_svc:
        mock_svc.run_step = AsyncMock(return_value=StepExecutionResult(
            success=True,
            output={"energy_density": 320.0, "success_probability": 0.85},
            duration_ms=80.0,
        ))
        with patch("app.agents.base_agent.get_session") as mock_gs:
            mock_session = AsyncMock()
            mock_session.__aenter__ = AsyncMock(return_value=mock_session)
            mock_session.__aexit__ = AsyncMock(return_value=False)
            mock_session.execute = AsyncMock(return_value=AsyncMock(
                scalar_one_or_none=AsyncMock(return_value=None)))
            mock_session.flush = AsyncMock()
            mock_session.add = lambda x: None
            mock_gs.return_value = mock_session

            output = await agent.execute_protocol(
                steps=steps, domain=DomainType.MATERIAL_SCIENCE, context=sample_context
            )

    assert output.all_steps_succeeded is True
    assert len(output.step_outcomes) == 3
    assert output.aggregated_metrics.get("energy_density") == pytest.approx(320.0)


@pytest.mark.asyncio
async def test_execute_protocol_tolerates_partial_failure(sample_context):
    """One failed step must NOT abort the whole protocol."""
    agent = ExecutorAgent()
    steps = [
        {"step_number": 1, "name": "Prepare", "action_type": "prepare_material", "parameters": {}},
        {"step_number": 2, "name": "Fail",    "action_type": "run_simulation",   "parameters": {}},
        {"step_number": 3, "name": "Measure", "action_type": "measure",          "parameters": {}},
    ]

    call_count = 0
    async def flaky_step(action_type, parameters, domain):
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            return StepExecutionResult(success=False, output={}, duration_ms=10.0,
                                       error_message="Simulated backend timeout")
        return StepExecutionResult(success=True, output={"energy_density": 300.0}, duration_ms=50.0)

    with patch("app.agents.executor_agent.experiment_execution_service") as mock_svc:
        mock_svc.run_step = flaky_step
        with patch("app.agents.base_agent.get_session") as mock_gs:
            mock_session = AsyncMock()
            mock_session.__aenter__ = AsyncMock(return_value=mock_session)
            mock_session.__aexit__ = AsyncMock(return_value=False)
            mock_session.execute = AsyncMock(return_value=AsyncMock(
                scalar_one_or_none=AsyncMock(return_value=None)))
            mock_session.flush = AsyncMock()
            mock_session.add = lambda x: None
            mock_gs.return_value = mock_session

            output = await agent.execute_protocol(
                steps=steps, domain=DomainType.MATERIAL_SCIENCE, context=sample_context
            )

    assert output.all_steps_succeeded is False
    assert len(output.step_outcomes) == 3
    failed = [o for o in output.step_outcomes if not o.success]
    assert len(failed) == 1
    assert "timeout" in failed[0].error_message.lower()


@pytest.mark.asyncio
async def test_execute_protocol_aggregates_numeric_metrics(sample_context):
    agent = ExecutorAgent()
    steps = [
        {"step_number": i, "name": f"Step{i}", "action_type": "measure", "parameters": {}}
        for i in range(1, 4)
    ]

    with patch("app.agents.executor_agent.experiment_execution_service") as mock_svc:
        # Each step returns a different value; mean should be 30.0
        values = [10.0, 30.0, 50.0]
        call_count = 0
        async def svc_run(*a, **kw):
            nonlocal call_count
            v = values[call_count % len(values)]
            call_count += 1
            return StepExecutionResult(success=True, output={"my_metric": v}, duration_ms=20.0)
        mock_svc.run_step = svc_run

        with patch("app.agents.base_agent.get_session") as mock_gs:
            mock_session = AsyncMock()
            mock_session.__aenter__ = AsyncMock(return_value=mock_session)
            mock_session.__aexit__ = AsyncMock(return_value=False)
            mock_session.execute = AsyncMock(return_value=AsyncMock(
                scalar_one_or_none=AsyncMock(return_value=None)))
            mock_session.flush = AsyncMock()
            mock_session.add = lambda x: None
            mock_gs.return_value = mock_session

            output = await agent.execute_protocol(
                steps=steps, domain=DomainType.GENERAL, context=sample_context
            )

    assert output.aggregated_metrics["my_metric"] == pytest.approx(30.0, abs=0.01)