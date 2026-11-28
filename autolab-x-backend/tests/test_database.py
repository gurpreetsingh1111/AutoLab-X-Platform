"""
AutoLab-X :: Tests — Database Layer (Phase 4)
Tests PostgreSQL ORM models, schema integrity, and Neo4j knowledge graph
service in isolation (no real DB needed — all I/O mocked).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.database.models import (
    AgentInstance,
    AgentRole,
    AgentStatus,
    DomainType,
    Experiment,
    ExperimentResult,
    ExperimentStatus,
    Hypothesis,
    HypothesisStatus,
    PPOCheckpoint,
    ResearchGoal,
    SystemEvent,
)


# ══════════════════════════════════════════════════════════════════════════════
# ORM model unit tests — no DB required
# ══════════════════════════════════════════════════════════════════════════════

class TestResearchGoalModel:
    def test_default_domain(self):
        g = ResearchGoal()
        assert g.domain == DomainType.GENERAL

    def test_repr(self):
        g = ResearchGoal(id=uuid.uuid4(), title="Battery Research")
        assert "ResearchGoal" in repr(g)
        assert "Battery Research" in repr(g)

    def test_priority_default(self):
        g = ResearchGoal()
        assert g.priority == 5

    def test_metadata_default(self):
        g = ResearchGoal()
        assert g.metadata_ == {}


class TestHypothesisModel:
    def test_default_scores(self):
        h = Hypothesis()
        assert h.confidence_score == 0.5
        assert h.novelty_score == 0.5
        assert h.feasibility_score == 0.5

    def test_default_status(self):
        h = Hypothesis()
        assert h.status == HypothesisStatus.GENERATED

    def test_repr_shows_confidence(self):
        h = Hypothesis(id=uuid.uuid4(), confidence_score=0.87)
        assert "0.87" in repr(h)


class TestExperimentModel:
    def test_default_status_is_pending(self):
        e = Experiment()
        assert e.status == ExperimentStatus.PENDING

    def test_default_retry_count(self):
        e = Experiment()
        assert e.retry_count == 0

    def test_repr(self):
        e = Experiment(id=uuid.uuid4(), status=ExperimentStatus.COMPLETED)
        assert "completed" in repr(e)


class TestAgentInstanceModel:
    def test_success_rate_zero_division(self):
        agent = AgentInstance(total_executions=0, successful_executions=0)
        assert agent.success_rate == 0.0

    def test_success_rate_calculation(self):
        agent = AgentInstance(total_executions=10, successful_executions=8)
        assert agent.success_rate == pytest.approx(0.8)

    def test_default_status_idle(self):
        agent = AgentInstance()
        assert agent.status == AgentStatus.IDLE

    def test_capabilities_default(self):
        agent = AgentInstance()
        assert agent.capabilities == []


class TestPPOCheckpointModel:
    def test_is_best_default(self):
        ck = PPOCheckpoint(
            checkpoint_path="/tmp/test.zip", timestep=1000,
            mean_reward=0.5, std_reward=0.1, episode_count=10,
        )
        assert ck.is_best is False


class TestSystemEventModel:
    def test_default_severity(self):
        e = SystemEvent(event_type="test", source="test_suite", message="test")
        assert e.severity == "info"

    def test_resolved_default(self):
        e = SystemEvent(event_type="test", source="test_suite", message="test")
        assert e.resolved is False


# ══════════════════════════════════════════════════════════════════════════════
# PostgreSQL session helpers — mock I/O
# ══════════════════════════════════════════════════════════════════════════════

class TestPostgresHelpers:

    @pytest.mark.asyncio
    async def test_check_db_health_healthy(self):
        from app.database.postgres import check_db_health

        mock_result = MagicMock()
        mock_result.mappings.return_value.first.return_value = {
            "pg_version": "PostgreSQL 16.1 on x86_64"
        }
        mock_session = AsyncMock()
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.commit = AsyncMock()
        mock_session.rollback = AsyncMock()
        mock_session.close = AsyncMock()

        with patch("app.database.postgres.get_session", return_value=mock_session):
            health = await check_db_health()
        assert health["status"] == "healthy"
        assert "16" in health.get("pg_version", "")

    @pytest.mark.asyncio
    async def test_check_db_health_unhealthy(self):
        from app.database.postgres import check_db_health

        with patch("app.database.postgres.get_session", side_effect=Exception("Connection refused")):
            health = await check_db_health()
        assert health["status"] == "unhealthy"
        assert "Connection refused" in health["error"]


# ══════════════════════════════════════════════════════════════════════════════
# Neo4j Knowledge Graph Service — mock driver
# ══════════════════════════════════════════════════════════════════════════════

class TestKnowledgeGraphService:

    @pytest.fixture
    def mock_neo4j_session(self):
        """Mock Neo4j async session with a fluent result API."""
        mock_result = AsyncMock()
        mock_result.single = AsyncMock(return_value={"node_uuid": "test-uuid-123"})
        mock_result.data = AsyncMock(return_value=[])

        session = AsyncMock()
        session.__aenter__ = AsyncMock(return_value=session)
        session.__aexit__ = AsyncMock(return_value=False)
        session.run = AsyncMock(return_value=mock_result)
        return session

    @pytest.mark.asyncio
    async def test_merge_node_returns_uuid(self, mock_neo4j_session):
        from app.services.knowledge_graph_service import KnowledgeGraphService

        with patch("app.services.knowledge_graph_service.get_neo4j_session",
                   return_value=mock_neo4j_session):
            kg = KnowledgeGraphService()
            result = await kg._merge_node(
                "Hypothesis", "test-uuid-123",
                {"statement": "S", "domain": "material_science"}
            )
        assert result == "test-uuid-123"

    @pytest.mark.asyncio
    async def test_add_research_goal_node(self, mock_neo4j_session):
        from app.services.knowledge_graph_service import KnowledgeGraphService

        with patch("app.services.knowledge_graph_service.get_neo4j_session",
                   return_value=mock_neo4j_session):
            kg = KnowledgeGraphService()
            goal_uuid = await kg.add_research_goal_node(
                str(uuid.uuid4()), "Battery Research", "material_science"
            )
        assert goal_uuid == "test-uuid-123"

    @pytest.mark.asyncio
    async def test_find_similar_hypotheses_returns_list(self, mock_neo4j_session):
        from app.services.knowledge_graph_service import KnowledgeGraphService

        mock_result = AsyncMock()
        mock_result.data = AsyncMock(return_value=[
            {"props": {"statement": "H1", "confidence": 0.8}},
            {"props": {"statement": "H2", "confidence": 0.6}},
        ])
        mock_neo4j_session.run = AsyncMock(return_value=mock_result)

        with patch("app.services.knowledge_graph_service.get_neo4j_session",
                   return_value=mock_neo4j_session):
            kg = KnowledgeGraphService()
            results = await kg.find_similar_hypotheses("material_science", limit=5)
        assert isinstance(results, list)

    @pytest.mark.asyncio
    async def test_get_node_raises_on_missing(self, mock_neo4j_session):
        from app.core.exceptions import KGNodeNotFoundError
        from app.services.knowledge_graph_service import KnowledgeGraphService

        mock_result = AsyncMock()
        mock_result.single = AsyncMock(return_value=None)   # node not found
        mock_neo4j_session.run = AsyncMock(return_value=mock_result)

        with patch("app.services.knowledge_graph_service.get_neo4j_session",
                   return_value=mock_neo4j_session):
            kg = KnowledgeGraphService()
            with pytest.raises(KGNodeNotFoundError):
                await kg.get_node("Hypothesis", "non-existent-uuid")

    @pytest.mark.asyncio
    async def test_get_experiment_lineage_returns_empty_on_miss(self, mock_neo4j_session):
        from app.services.knowledge_graph_service import KnowledgeGraphService

        mock_result = AsyncMock()
        mock_result.single = AsyncMock(return_value=None)
        mock_neo4j_session.run = AsyncMock(return_value=mock_result)

        with patch("app.services.knowledge_graph_service.get_neo4j_session",
                   return_value=mock_neo4j_session):
            kg = KnowledgeGraphService()
            lineage = await kg.get_experiment_lineage("missing-uuid")
        assert lineage == {}


# ══════════════════════════════════════════════════════════════════════════════
# PPO service — no real GPU/gym needed
# ══════════════════════════════════════════════════════════════════════════════

class TestPPOService:

    def test_predict_returns_neutral_when_deps_missing(self):
        """If SB3/gymnasium not installed, predict falls back to neutral action."""
        import numpy as np
        from app.services.ppo_service import PPOService

        svc = PPOService()
        obs = np.zeros(32, dtype=np.float32)

        with patch("app.services.ppo_service.PPO", None):
            action = svc.predict_research_action(obs)
        assert -1.0 <= action.novelty_bias <= 1.0

    def test_record_transition_grows_buffer(self):
        import numpy as np
        from app.services.ppo_service import PPOService

        svc = PPOService()
        obs = np.zeros(32, dtype=np.float32)
        act = np.zeros(8, dtype=np.float32)

        assert svc.replay_buffer_size() == 0
        svc.record_transition(obs, act, reward=0.5)
        assert svc.replay_buffer_size() == 1
        svc.record_transition(obs, act, reward=-0.3)
        assert svc.replay_buffer_size() == 2

    @pytest.mark.asyncio
    async def test_train_on_buffer_returns_none_when_insufficient(self):
        import numpy as np
        from app.services.ppo_service import PPOService

        svc = PPOService()
        obs = np.zeros(32, dtype=np.float32)
        act = np.zeros(8, dtype=np.float32)
        # Only 5 transitions — below min_transitions=32
        for _ in range(5):
            svc.record_transition(obs, act, reward=0.1)

        result = await svc.train_on_buffer(min_transitions=32)
        assert result is None

    def test_build_observation_shape(self):
        import numpy as np
        from app.services.ppo_service import build_observation

        obs = build_observation(
            recent_rewards=[0.1, 0.2, 0.3],
            recent_success_rates=[0.8],
            recent_novelty_scores=[0.6],
            recent_efficiency_scores=[0.7],
            domain_one_hot=[0, 1, 0, 0, 0, 0, 0],
            agent_error_rate=0.05,
            iteration_count=5,
        )
        assert obs.shape == (32,)
        assert obs.dtype == np.float32

    def test_research_action_from_array_clips_values(self):
        import numpy as np
        from app.services.ppo_service import ResearchAction

        arr = np.array([2.0, -3.5, 0.5, 0.1, 0.0, 0.0, 0.3, 0.0])
        action = ResearchAction.from_array(arr)
        assert action.novelty_bias == pytest.approx(1.0)   # clipped from 2.0
        assert action.risk_tolerance == pytest.approx(-1.0)  # clipped from -3.5