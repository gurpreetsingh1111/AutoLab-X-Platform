"""
AutoLab-X :: Knowledge Graph Domain Service
High-level scientific graph operations built on top of the raw Neo4j driver
(app/database/neo4j.py). This is what the Memory Agent and other services
call — it knows about Hypotheses, Experiments, Materials, Discoveries, and
how they relate, not about Cypher syntax mechanics.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from neo4j.exceptions import Neo4jError

from app.core.exceptions import KGConnectionError, KGNodeNotFoundError
from app.core.logging import get_logger
from app.database.neo4j import get_neo4j_session

log = get_logger(__name__)


async def create_schema_constraints() -> None:
    """Idempotent constraint / index creation. Call once at startup."""
    constraints = [
        "CREATE CONSTRAINT hypothesis_uuid IF NOT EXISTS FOR (h:Hypothesis) REQUIRE h.uuid IS UNIQUE",
        "CREATE CONSTRAINT experiment_uuid IF NOT EXISTS FOR (e:Experiment) REQUIRE e.uuid IS UNIQUE",
        "CREATE CONSTRAINT material_uuid  IF NOT EXISTS FOR (m:Material)   REQUIRE m.uuid IS UNIQUE",
        "CREATE CONSTRAINT discovery_uuid IF NOT EXISTS FOR (d:Discovery)  REQUIRE d.uuid IS UNIQUE",
        "CREATE CONSTRAINT goal_uuid      IF NOT EXISTS FOR (g:ResearchGoal) REQUIRE g.uuid IS UNIQUE",
        "CREATE CONSTRAINT concept_name   IF NOT EXISTS FOR (c:Concept)    REQUIRE c.name IS UNIQUE",
        "CREATE INDEX hypothesis_domain   IF NOT EXISTS FOR (h:Hypothesis) ON (h.domain)",
        "CREATE INDEX experiment_status   IF NOT EXISTS FOR (e:Experiment) ON (e.status)",
        "CREATE FULLTEXT INDEX concept_search IF NOT EXISTS FOR (c:Concept) ON EACH [c.name, c.description]",
    ]
    async with get_neo4j_session() as session:
        for cypher in constraints:
            try:
                await session.run(cypher)
            except Neo4jError as exc:
                log.warning("kg.constraint.skip", error=str(exc))


class KnowledgeGraphService:
    """Domain-level facade over the scientific knowledge graph."""

    # ── Node creation ──────────────────────────────────────────────────────────
    async def _merge_node(self, label: str, uuid_val: str, properties: Dict[str, Any]) -> str:
        props = {**properties, "uuid": uuid_val}
        props.setdefault("created_at", datetime.now(timezone.utc).isoformat())
        cypher = (
            f"MERGE (n:{label} {{uuid: $uuid}}) "
            f"ON CREATE SET n += $props "
            f"ON MATCH  SET n.updated_at = $updated "
            f"RETURN n.uuid AS node_uuid"
        )
        try:
            async with get_neo4j_session() as session:
                result = await session.run(
                    cypher,
                    uuid=uuid_val,
                    props=props,
                    updated=datetime.now(timezone.utc).isoformat(),
                )
                record = await result.single()
                return record["node_uuid"]
        except Neo4jError as exc:
            raise KGConnectionError(f"Failed to merge {label} node: {exc}") from exc

    async def add_research_goal_node(self, goal_uuid: str, title: str, domain: str) -> str:
        return await self._merge_node(
            "ResearchGoal", goal_uuid, {"title": title, "domain": domain}
        )

    async def add_hypothesis_node(
        self,
        hypothesis_uuid: str,
        research_goal_uuid: str,
        statement: str,
        domain: str,
        confidence: float,
        novelty: float,
    ) -> str:
        node_uuid = await self._merge_node(
            "Hypothesis",
            hypothesis_uuid,
            {
                "statement": statement,
                "domain": domain,
                "confidence": confidence,
                "novelty": novelty,
                "validation_count": 0,
            },
        )
        await self._create_relationship(
            research_goal_uuid, hypothesis_uuid, "HAS_HYPOTHESIS"
        )
        return node_uuid

    async def add_experiment_node(
        self, experiment_uuid: str, hypothesis_uuid: str, title: str, status: str
    ) -> str:
        node_uuid = await self._merge_node(
            "Experiment", experiment_uuid, {"title": title, "status": status}
        )
        await self._create_relationship(experiment_uuid, hypothesis_uuid, "TESTS")
        return node_uuid

    async def add_material_node(
        self, name: str, material_type: str, properties: Optional[Dict[str, Any]] = None
    ) -> str:
        material_uuid = str(uuid.uuid4())
        return await self._merge_node(
            "Material", material_uuid, {"name": name, "type": material_type, **(properties or {})}
        )

    async def add_discovery_node(
        self, experiment_uuid: str, discovery_text: str, significance: float
    ) -> str:
        disc_uuid = str(uuid.uuid4())
        node_uuid = await self._merge_node(
            "Discovery", disc_uuid, {"text": discovery_text, "significance": significance}
        )
        await self._create_relationship(experiment_uuid, disc_uuid, "LED_TO")
        return node_uuid

    async def update_experiment_status(self, experiment_uuid: str, status: str, reward: Optional[float] = None) -> None:
        updates: Dict[str, Any] = {"status": status, "updated_at": datetime.now(timezone.utc).isoformat()}
        if reward is not None:
            updates["reward"] = reward
        cypher = "MATCH (e:Experiment {uuid: $uuid}) SET e += $updates"
        async with get_neo4j_session() as session:
            await session.run(cypher, uuid=experiment_uuid, updates=updates)

    async def mark_hypothesis_outcome(self, hypothesis_uuid: str, validated: bool) -> None:
        cypher = (
            "MATCH (h:Hypothesis {uuid: $uuid}) "
            "SET h.validation_count = coalesce(h.validation_count, 0) + 1, "
            "    h.last_outcome = $outcome, "
            "    h.updated_at = $updated"
        )
        async with get_neo4j_session() as session:
            await session.run(
                cypher,
                uuid=hypothesis_uuid,
                outcome="validated" if validated else "invalidated",
                updated=datetime.now(timezone.utc).isoformat(),
            )

    # ── Relationships ──────────────────────────────────────────────────────────
    async def _create_relationship(
        self, src_uuid: str, tgt_uuid: str, rel_type: str, properties: Optional[Dict[str, Any]] = None
    ) -> None:
        props = {**(properties or {}), "created_at": datetime.now(timezone.utc).isoformat()}
        cypher = (
            f"MATCH (a {{uuid: $src}}), (b {{uuid: $tgt}}) "
            f"MERGE (a)-[r:{rel_type}]->(b) "
            f"ON CREATE SET r += $props"
        )
        try:
            async with get_neo4j_session() as session:
                await session.run(cypher, src=src_uuid, tgt=tgt_uuid, props=props)
        except Neo4jError as exc:
            raise KGConnectionError(f"Failed to create {rel_type} relationship: {exc}") from exc

    async def link_experiment_to_material(self, experiment_uuid: str, material_uuid: str) -> None:
        await self._create_relationship(experiment_uuid, material_uuid, "USES")

    # ── Queries ────────────────────────────────────────────────────────────────
    async def get_node(self, label: str, uuid_val: str) -> Dict[str, Any]:
        cypher = f"MATCH (n:{label} {{uuid: $uuid}}) RETURN properties(n) AS props"
        async with get_neo4j_session() as session:
            result = await session.run(cypher, uuid=uuid_val)
            record = await result.single()
            if not record:
                raise KGNodeNotFoundError(f"{label} node not found", details={"uuid": uuid_val})
            return dict(record["props"])

    async def find_similar_hypotheses(
        self, domain: str, confidence_min: float = 0.0, limit: int = 10
    ) -> List[Dict[str, Any]]:
        cypher = (
            "MATCH (h:Hypothesis {domain: $domain}) "
            "WHERE h.confidence >= $conf_min "
            "RETURN properties(h) AS props "
            "ORDER BY h.confidence DESC LIMIT $limit"
        )
        async with get_neo4j_session() as session:
            result = await session.run(cypher, domain=domain, conf_min=confidence_min, limit=limit)
            records = await result.data()
            return [r["props"] for r in records]

    async def get_neighbours(
        self, uuid_val: str, max_hops: int = 2, rel_types: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        rel_filter = f":{'|'.join(rel_types)}" if rel_types else ""
        cypher = (
            f"MATCH (start {{uuid: $uuid}})-[r{rel_filter}*1..{max_hops}]-(n) "
            f"RETURN DISTINCT properties(n) AS props, labels(n) AS labels"
        )
        async with get_neo4j_session() as session:
            result = await session.run(cypher, uuid=uuid_val)
            records = await result.data()
            return [{"labels": r["labels"], **r["props"]} for r in records]

    async def get_experiment_lineage(self, experiment_uuid: str) -> Dict[str, Any]:
        """Full causal chain: ResearchGoal -> Hypothesis -> Experiment -> Discovery."""
        cypher = """
        MATCH (g:ResearchGoal)-[:HAS_HYPOTHESIS]->(h:Hypothesis)
              <-[:TESTS]-(e:Experiment {uuid: $uuid})
        OPTIONAL MATCH (e)-[:LED_TO]->(d:Discovery)
        RETURN properties(g) AS goal,
               properties(h) AS hypothesis,
               properties(e) AS experiment,
               collect(properties(d)) AS discoveries
        """
        async with get_neo4j_session() as session:
            result = await session.run(cypher, uuid=experiment_uuid)
            record = await result.single()
            if not record:
                return {}
            return {
                "goal": record["goal"],
                "hypothesis": record["hypothesis"],
                "experiment": record["experiment"],
                "discoveries": record["discoveries"],
            }

    async def get_domain_summary(self, domain: str) -> Dict[str, Any]:
        cypher = """
        MATCH (h:Hypothesis {domain: $domain})
        OPTIONAL MATCH (e:Experiment)-[:TESTS]->(h)
        OPTIONAL MATCH (e)-[:LED_TO]->(d:Discovery)
        RETURN count(DISTINCT h) AS hypothesis_count,
               count(DISTINCT e) AS experiment_count,
               count(DISTINCT d) AS discovery_count,
               avg(h.confidence)  AS avg_confidence
        """
        async with get_neo4j_session() as session:
            result = await session.run(cypher, domain=domain)
            record = await result.single()
            return dict(record) if record else {}

    async def get_historical_metric_values(
        self, domain: str, metric_name: str, limit: int = 50
    ) -> List[float]:
        """
        Pull recent reward/metric history for a domain — used by the Critic
        Agent's z-score anomaly detection and by the Evolution Agent's
        reward normalisation.
        """
        cypher = (
            "MATCH (e:Experiment)-[:TESTS]->(h:Hypothesis {domain: $domain}) "
            "WHERE e.reward IS NOT NULL "
            "RETURN e.reward AS value ORDER BY e.updated_at DESC LIMIT $limit"
        )
        async with get_neo4j_session() as session:
            result = await session.run(cypher, domain=domain, limit=limit)
            records = await result.data()
            return [r["value"] for r in records if r["value"] is not None]


knowledge_graph_service = KnowledgeGraphService()