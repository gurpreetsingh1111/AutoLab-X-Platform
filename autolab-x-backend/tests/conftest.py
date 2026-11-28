"""
AutoLab-X :: Test Configuration & Shared Fixtures
pytest-asyncio fixtures used across all test modules.
Runs entirely in-memory / against a test DB — no real LLM calls.
"""

from __future__ import annotations

import asyncio
import json
from typing import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
import pytest_asyncio

from app.core.logging import configure_logging
from app.core.settings import Settings

configure_logging()


# ── pytest-asyncio config ──────────────────────────────────────────────────────
@pytest.fixture(scope="session")
def event_loop():
    """Single event loop for the whole test session."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


# ── Settings override ──────────────────────────────────────────────────────────
@pytest.fixture(scope="session", autouse=True)
def override_settings():
    """Patch settings with safe test values before any import side-effects."""
    with patch("app.core.settings.settings") as mock_settings:
        mock_settings.APP_NAME = "AutoLab-X-Test"
        mock_settings.APP_VERSION = "test"
        mock_settings.DEBUG = True
        mock_settings.LOG_LEVEL = "WARNING"
        mock_settings.LLM_PROVIDER.value = "openai"
        mock_settings.LLM_MODEL_NAME = "gpt-4o"
        mock_settings.LLM_TEMPERATURE = 0.1
        mock_settings.LLM_MAX_TOKENS = 1000
        mock_settings.LLM_REQUEST_TIMEOUT = 10
        mock_settings.AGENT_MAX_RETRIES = 1
        mock_settings.AGENT_RETRY_DELAY_SECONDS = 0.0
        mock_settings.AGENT_TIMEOUT_SECONDS = 30
        mock_settings.HEALING_ENABLED = True
        mock_settings.HEALING_ANOMALY_THRESHOLD = 2.5
        mock_settings.HEALING_MAX_AUTO_RETRIES = 1
        mock_settings.HEALING_CIRCUIT_BREAKER_FAILURE_THRESHOLD = 5
        mock_settings.HEALING_CIRCUIT_BREAKER_RESET_SECONDS = 5
        mock_settings.PPO_CHECKPOINT_DIR = "/tmp/autolab_test_ppo"
        mock_settings.PPO_OBSERVATION_DIM = 32
        mock_settings.PPO_ACTION_DIM = 8
        mock_settings.SIM_MIN_SUCCESS_RATE = 0.6
        mock_settings.SIM_MAX_SUCCESS_RATE = 0.9
        mock_settings.SIM_NOISE_STD = 0.02
        mock_settings.SIM_LATENCY_MS_MIN = 1
        mock_settings.SIM_LATENCY_MS_MAX = 5
        yield mock_settings


# ── Mock LLM service ──────────────────────────────────────────────────────────
class MockLLMService:
    """Returns pre-canned JSON responses for each agent schema."""

    RESPONSES: dict = {
        "scientist": json.dumps({
            "candidates": [
                {
                    "statement": "Adding graphene oxide to LiFePO4 cathodes increases energy density by 25%.",
                    "rationale": "Graphene oxide's high conductivity improves electron transport.",
                    "confidence_score": 0.78,
                    "novelty_score": 0.85,
                    "feasibility_score": 0.70,
                    "suggested_variables": ["graphene_concentration", "annealing_temp"],
                    "expected_mechanism": "Enhanced electron mobility via conjugated carbon network.",
                },
                {
                    "statement": "Silicon nanowire anodes reduce lithium plating by 40%.",
                    "rationale": "High surface area accommodates Li-ion intercalation without dendrite formation.",
                    "confidence_score": 0.65,
                    "novelty_score": 0.72,
                    "feasibility_score": 0.60,
                    "suggested_variables": ["nanowire_diameter", "electrolyte_concentration"],
                    "expected_mechanism": "Stress distribution in nanowire geometry.",
                },
            ],
            "domain_assessment": "Material science energy storage is a high-impact domain.",
        }),
        "planner": json.dumps({
            "experiment_title": "Graphene Oxide Cathode Enhancement Study",
            "experiment_description": "Test graphene oxide concentration effect on LiFePO4 energy density.",
            "steps": [
                {
                    "step_number": 1, "name": "Prepare material",
                    "description": "Mix graphene oxide with LiFePO4 at 5 wt%",
                    "action_type": "prepare_material",
                    "parameters": {"graphene_wt_pct": 5, "mixing_time_min": 30},
                    "expected_output": "Homogeneous composite powder",
                    "estimated_duration_seconds": 60.0, "safety_notes": "",
                },
                {
                    "step_number": 2, "name": "Run simulation",
                    "description": "Simulate electrochemical cycling at 0.1C rate",
                    "action_type": "run_simulation",
                    "parameters": {"c_rate": 0.1, "n_cycles": 5, "voltage_window": [2.5, 4.2]},
                    "expected_output": "Discharge capacity curve",
                    "estimated_duration_seconds": 120.0, "safety_notes": "",
                },
                {
                    "step_number": 3, "name": "Measure energy density",
                    "description": "Calculate gravimetric energy density from discharge data",
                    "action_type": "measure",
                    "parameters": {"metric": "energy_density", "unit": "Wh/kg"},
                    "expected_output": "Energy density value",
                    "estimated_duration_seconds": 30.0, "safety_notes": "",
                },
            ],
            "independent_variables": ["graphene_wt_pct"],
            "dependent_variables": ["energy_density", "coulombic_efficiency"],
            "controls": ["pristine_LiFePO4_baseline"],
            "success_criteria": "Energy density > 300 Wh/kg with coulombic efficiency > 95%",
            "estimated_total_duration_seconds": 210.0,
        }),
        "critic": json.dumps({
            "hypothesis_supported": True,
            "confidence": 0.82,
            "critic_score": 7.8,
            "reward_components": {
                "success_score": 8.5,
                "novelty_score": 6.0,
                "efficiency_score": 7.2,
            },
            "feedback": "Results strongly support the hypothesis. Energy density exceeded the threshold.",
            "anomalies": [],
            "recommended_next_action": "validate",
        }),
        "memory": json.dumps({
            "is_significant_discovery": True,
            "discovery_summary": "Graphene oxide at 5 wt% increases LiFePO4 energy density by ~23%.",
            "significance_score": 0.82,
            "tags": ["graphene", "LiFePO4", "energy_density", "cathode"],
            "related_concepts": ["electron_transport", "conductivity_enhancement"],
        }),
        "evolution": json.dumps({
            "strategy_summary": "Shifting toward higher-novelty graphene composites with moderate risk.",
            "what_changed": "Increased novelty_bias from 0.2 to 0.5 based on strong recent reward signal.",
            "confidence_in_shift": 0.75,
        }),
    }

    async def complete_json(self, system_prompt: str, user_prompt: str, **kwargs) -> str:
        prompt_lower = (system_prompt + user_prompt).lower()
        if "scientist" in prompt_lower or "hypothesis" in prompt_lower and "candidate" in prompt_lower:
            return self.RESPONSES["scientist"]
        if "planner" in prompt_lower or "protocol" in prompt_lower:
            return self.RESPONSES["planner"]
        if "critic" in prompt_lower or "evaluate" in prompt_lower:
            return self.RESPONSES["critic"]
        if "memory" in prompt_lower or "discovery" in prompt_lower:
            return self.RESPONSES["memory"]
        if "evolution" in prompt_lower or "strategy" in prompt_lower:
            return self.RESPONSES["evolution"]
        return json.dumps({"reply": "Mock LLM response."})

    async def aclose(self) -> None:
        pass


@pytest.fixture
def mock_llm():
    return MockLLMService()


# ── Mock DB session ───────────────────────────────────────────────────────────
@pytest.fixture
def mock_session():
    session = AsyncMock()
    session.add = MagicMock()
    session.flush = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.close = AsyncMock()
    session.execute = AsyncMock()
    session.get = AsyncMock(return_value=None)
    return session


# ── Common UUIDs for tests ─────────────────────────────────────────────────────
@pytest.fixture
def sample_goal_id():
    return uuid4()


@pytest.fixture
def sample_hypothesis_id():
    return uuid4()


@pytest.fixture
def sample_experiment_id():
    return uuid4()


# ── AgentExecutionContext fixture ──────────────────────────────────────────────
@pytest.fixture
def sample_context(sample_goal_id, sample_hypothesis_id, sample_experiment_id):
    from app.agents.base_agent import AgentExecutionContext
    return AgentExecutionContext(
        research_goal_id=sample_goal_id,
        hypothesis_id=sample_hypothesis_id,
        experiment_id=sample_experiment_id,
        trace_id="test-trace-001",
        extra={"domain": "material_science", "iteration": 1},
    )