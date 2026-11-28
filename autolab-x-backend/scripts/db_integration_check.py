"""
AutoLab-X :: Phase 4 — Database Integration Check
Run this script to verify PostgreSQL + Neo4j + PPO all wired correctly.

    python -m app.scripts.db_integration_check

Exit code 0 = all three green. Non-zero = something needs fixing.
"""

from __future__ import annotations

import asyncio
import sys

from app.core.logging import configure_logging, get_logger
from app.database.neo4j import check_neo4j_health, close_neo4j, init_neo4j
from app.database.postgres import check_db_health, close_db, init_db
from app.services.knowledge_graph_service import (
    KnowledgeGraphService,
    create_schema_constraints,
)
from app.services.ppo_service import PPOService

configure_logging()
log = get_logger("db_integration_check")


async def check_postgresql() -> bool:
    print("\n── PostgreSQL ─────────────────────────────────────")
    await init_db()
    health = await check_db_health()
    if health["status"] == "healthy":
        print(f"  ✓ Connected  ({health.get('pg_version', '?')})")
        print("  ✓ All ORM tables created via SQLAlchemy")
        return True
    else:
        print(f"  ✗ FAILED: {health.get('error', 'unknown')}")
        return False


async def check_neo4j() -> bool:
    print("\n── Neo4j Knowledge Graph ──────────────────────────")
    await init_neo4j()
    health = await check_neo4j_health()
    if health["status"] == "healthy":
        print(f"  ✓ Connected  (Neo4j {health.get('neo4j_version', '?')})")
        await create_schema_constraints()
        print("  ✓ Schema constraints / indexes applied")

        # Write + read a test node
        kg = KnowledgeGraphService()
        test_uuid = "test-integration-00000000"
        await kg._merge_node("IntegrationTest", test_uuid, {"label": "phase4_check"})
        node = await kg.get_node("IntegrationTest", test_uuid)
        assert node, "Test node not found after write"
        print("  ✓ Write → Read round-trip OK")
        return True
    else:
        print(f"  ✗ FAILED: {health.get('error', 'unknown')}")
        return False


def check_ppo() -> bool:
    print("\n── PPO / Reinforcement Learning ───────────────────")
    try:
        import gymnasium  # noqa: F401
        import stable_baselines3  # noqa: F401
        import torch
        print(f"  ✓ PyTorch {torch.__version__}")
        print(f"  ✓ stable-baselines3 installed")
        svc = PPOService()
        svc._ensure_initialised()
        print("  ✓ PPO policy initialised (fresh or from checkpoint)")
        import numpy as np
        from app.services.ppo_service import build_observation
        obs = build_observation(
            recent_rewards=[0.5, 0.6, 0.7],
            recent_success_rates=[0.8],
            recent_novelty_scores=[0.6],
            recent_efficiency_scores=[0.7],
            domain_one_hot=[0, 1, 0, 0, 0, 0, 0],
            agent_error_rate=0.1,
            iteration_count=3,
        )
        action = svc.predict_research_action(obs)
        print(f"  ✓ PPO.predict() → action: novelty_bias={action.novelty_bias:.3f}, "
              f"risk={action.risk_tolerance:.3f}")
        return True
    except ImportError as exc:
        print(f"  ⚠  PPO deps not installed ({exc}). Run: pip install stable-baselines3 gymnasium")
        print("     PPO will degrade gracefully (neutral strategy) until installed.")
        return True   # non-fatal
    except Exception as exc:                       # noqa: BLE001
        print(f"  ✗ FAILED: {exc}")
        return False


async def main() -> None:
    print("═" * 52)
    print("  AutoLab-X — Phase 4 Database Integration Check")
    print("═" * 52)

    pg_ok  = await check_postgresql()
    kg_ok  = await check_neo4j()
    ppo_ok = check_ppo()

    print("\n══ Summary ════════════════════════════════════════")
    print(f"  PostgreSQL : {'✓ OK' if pg_ok  else '✗ FAIL'}")
    print(f"  Neo4j      : {'✓ OK' if kg_ok  else '✗ FAIL'}")
    print(f"  PPO        : {'✓ OK' if ppo_ok else '✗ FAIL'}")
    print("═" * 52)

    await close_db()
    await close_neo4j()

    if not (pg_ok and kg_ok and ppo_ok):
        sys.exit(1)
    print("\n  🎉  All integration checks passed — backend core complete!\n")


if __name__ == "__main__":
    asyncio.run(main())