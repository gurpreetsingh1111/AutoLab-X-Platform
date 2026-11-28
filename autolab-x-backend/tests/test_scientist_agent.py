"""
AutoLab-X :: Tests — Scientist Agent
Tests hypothesis generation, novelty scoring, ranking, and schema validation.
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
import pytest_asyncio

from app.agents.scientist_agent import (
    HypothesisCandidate,
    ScientistAgent,
    ScientistOutput,
    _jaccard_similarity,
)
from app.database.models import DomainType


# ── Unit: schema validation ────────────────────────────────────────────────────

def test_hypothesis_candidate_schema_valid():
    c = HypothesisCandidate(
        statement="Graphene improves battery energy density.",
        rationale="High electron mobility.",
        confidence_score=0.8,
        novelty_score=0.7,
        feasibility_score=0.6,
    )
    assert c.confidence_score == 0.8
    assert c.statement.startswith("Graphene")


def test_hypothesis_candidate_rejects_out_of_range():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        HypothesisCandidate(
            statement="X",
            rationale="Y",
            confidence_score=1.5,   # > 1.0 — invalid
            novelty_score=0.5,
            feasibility_score=0.5,
        )


def test_scientist_output_multiple_candidates():
    out = ScientistOutput(
        candidates=[
            HypothesisCandidate(statement="H1.", rationale="R1.", confidence_score=0.9,
                                novelty_score=0.8, feasibility_score=0.7),
            HypothesisCandidate(statement="H2.", rationale="R2.", confidence_score=0.5,
                                novelty_score=0.5, feasibility_score=0.5),
        ]
    )
    assert len(out.candidates) == 2


# ── Unit: Jaccard similarity ───────────────────────────────────────────────────

def test_jaccard_identical():
    assert _jaccard_similarity("foo bar baz", "foo bar baz") == pytest.approx(1.0)


def test_jaccard_disjoint():
    assert _jaccard_similarity("alpha beta", "gamma delta") == pytest.approx(0.0)


def test_jaccard_partial():
    sim = _jaccard_similarity("graphene oxide battery", "graphene silicon anode")
    assert 0.0 < sim < 1.0


def test_jaccard_empty():
    assert _jaccard_similarity("", "") == pytest.approx(0.0)


# ── Unit: prompt construction ──────────────────────────────────────────────────

def test_build_prompt_contains_goal():
    agent = ScientistAgent()
    from app.agents.base_agent import AgentExecutionContext
    ctx = AgentExecutionContext(trace_id="t1")
    sys_p, user_p = agent.build_prompt(
        ctx,
        goal_title="Better battery",
        goal_description="High energy density research",
        domain=DomainType.MATERIAL_SCIENCE,
        n_candidates=3,
        prior_hypotheses=["Old hypothesis about silicon."],
    )
    assert "Better battery" in user_p
    assert "Old hypothesis about silicon." in user_p
    assert "3" in user_p
    assert "material_science" in user_p


def test_build_prompt_system_contains_schema():
    agent = ScientistAgent()
    from app.agents.base_agent import AgentExecutionContext
    ctx = AgentExecutionContext(trace_id="t2")
    sys_p, _ = agent.build_prompt(
        ctx, goal_title="G", goal_description="D",
        domain=DomainType.GENERAL, n_candidates=1,
    )
    assert "Scientist Agent" in sys_p
    assert "JSON" in sys_p


# ── Integration: run() with mock LLM ─────────────────────────────────────────

@pytest.mark.asyncio
async def test_scientist_run_success(mock_llm, sample_context):
    agent = ScientistAgent(llm=mock_llm)

    with (
        patch("app.agents.base_agent.get_session") as mock_gs,
        patch("app.agents.scientist_agent.knowledge_graph_service") as mock_kg,
    ):
        # Mock DB session
        mock_session = AsyncMock()
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)
        mock_session.execute = AsyncMock(return_value=AsyncMock(scalar_one_or_none=AsyncMock(return_value=None)))
        mock_session.flush = AsyncMock()
        mock_session.add = lambda x: None
        mock_gs.return_value = mock_session

        # Mock KG novelty check
        mock_kg.find_similar_hypotheses = AsyncMock(return_value=[])

        result = await agent.run(
            sample_context,
            goal_title="Find better battery material",
            goal_description="Explore graphene composites",
            domain=DomainType.MATERIAL_SCIENCE,
            n_candidates=2,
            prior_hypotheses=[],
        )

    assert result.success is True
    assert result.data is not None
    assert len(result.data.candidates) >= 1
    top = result.data.candidates[0]
    assert 0.0 <= top.confidence_score <= 1.0
    assert 0.0 <= top.novelty_score <= 1.0


@pytest.mark.asyncio
async def test_scientist_run_bad_json(sample_context):
    """Scientist agent must handle invalid LLM JSON gracefully."""
    bad_llm = AsyncMock()
    bad_llm.complete_json = AsyncMock(return_value="NOT JSON {{{{")

    agent = ScientistAgent(llm=bad_llm)

    with (
        patch("app.agents.base_agent.get_session") as mock_gs,
        patch("app.agents.scientist_agent.knowledge_graph_service"),
    ):
        mock_session = AsyncMock()
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)
        mock_session.execute = AsyncMock(return_value=AsyncMock(scalar_one_or_none=AsyncMock(return_value=None)))
        mock_session.flush = AsyncMock()
        mock_session.add = lambda x: None
        mock_gs.return_value = mock_session

        result = await agent.run(
            sample_context,
            goal_title="Test",
            goal_description="Test",
            domain=DomainType.GENERAL,
            n_candidates=1,
        )

    assert result.success is False
    assert result.error is not None


@pytest.mark.asyncio
async def test_scientist_post_process_penalises_duplicates(sample_context):
    """Novelty_score must be capped when KG returns a very similar hypothesis."""
    agent = ScientistAgent()
    sample_context.extra["domain"] = "material_science"

    from app.agents.scientist_agent import HypothesisCandidate, ScientistOutput

    parsed = ScientistOutput(
        candidates=[
            HypothesisCandidate(
                statement="Graphene oxide increases battery energy density.",
                rationale="High conductivity.",
                confidence_score=0.8, novelty_score=0.9, feasibility_score=0.7,
            )
        ]
    )

    with patch("app.agents.scientist_agent.knowledge_graph_service") as mock_kg:
        mock_kg.find_similar_hypotheses = AsyncMock(return_value=[{
            "statement": "Graphene oxide increases battery energy density significantly."
        }])
        result = await agent.post_process(parsed, sample_context)

    # High Jaccard overlap → novelty penalised
    assert result.candidates[0].novelty_score <= 0.2


def test_scientist_capabilities():
    agent = ScientistAgent()
    caps = agent.capabilities()
    assert "hypothesis_generation" in caps
    assert "novelty_scoring" in caps