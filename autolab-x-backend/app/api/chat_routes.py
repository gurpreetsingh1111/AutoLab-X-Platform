"""
AutoLab-X :: Chat API Routes
Natural-language interface for human-AI collaboration: researchers can ask
about status, approve/reject hypotheses, or kick off new research goals
conversationally. This is a lightweight intent router backed by the LLM
service — not a full agent (no persistent execution log row), since it's
a UX convenience layer over the same orchestrator/services other routes use.
"""

from __future__ import annotations

import json
from typing import Any, Dict
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException

from app.core.exceptions import AutoLabException, LLMParsingError
from app.core.logging import get_logger
from app.database.models import DomainType, HypothesisStatus
from app.schemas.agent import ChatRequest, ChatResponse
from app.services.knowledge_graph_service import knowledge_graph_service
from app.services.llm_service import llm_service
from app.services.pipeline_orchestrator import pipeline_orchestrator
from app.services.self_healing_service import self_healing_service

log = get_logger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])

_INTENT_SYSTEM_PROMPT = """You are the natural-language router for AutoLab-X, \
an autonomous research system. Classify the user's message into exactly one \
intent and extract relevant parameters.

Valid intents:
- "start_experiment": user wants to start new research on a topic
- "query_status": user wants to know system/experiment/agent status
- "query_domain_summary": user wants a summary of progress in a research domain
- "general": anything else (greetings, questions about the system itself)

Respond with ONLY a JSON object: \
{"intent": "...", "params": {...}, "reasoning": "..."}

For start_experiment, params should include: goal_title, goal_description, \
domain (one of: organic_synthesis, material_science, drug_discovery, \
climate_chemistry, semiconductor, biotechnology, general).
For query_domain_summary, params should include: domain.
"""


@router.post("", response_model=ChatResponse, summary="Conversational interface to AutoLab-X")
async def chat(payload: ChatRequest) -> ChatResponse:
    conversation_id = payload.conversation_id or uuid4()

    try:
        raw_intent = await llm_service.complete_json(
            system_prompt=_INTENT_SYSTEM_PROMPT,
            user_prompt=payload.message,
            temperature=0.1,
        )
        intent_payload = _safe_parse(raw_intent)
    except Exception as exc:  # noqa: BLE001
        log.warning("chat.intent_classification_failed", error=str(exc))
        intent_payload = {"intent": "general", "params": {}, "reasoning": "fallback"}

    intent = intent_payload.get("intent", "general")
    params = intent_payload.get("params", {})
    actions_taken: list[str] = []
    metadata: Dict[str, Any] = {}

    try:
        if intent == "start_experiment":
            reply, metadata = await _handle_start_experiment(params)
            actions_taken.append("pipeline_orchestrator.run_full_cycle")

        elif intent == "query_status":
            reply, metadata = await _handle_query_status()

        elif intent == "query_domain_summary":
            reply, metadata = await _handle_domain_summary(params)

        else:
            reply = await _handle_general(payload.message, payload.history)

    except AutoLabException as exc:
        reply = f"I ran into an issue handling that: {exc.message}"
        metadata = {"error": exc.to_dict()}

    return ChatResponse(
        conversation_id=conversation_id,
        reply=reply,
        intent=intent,
        actions_taken=actions_taken,
        suggested_followups=_suggest_followups(intent),
        metadata=metadata,
    )


def _safe_parse(raw: str) -> Dict[str, Any]:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("```")[1]
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise LLMParsingError(f"Chat intent router returned invalid JSON: {raw[:200]}") from exc


async def _handle_start_experiment(params: Dict[str, Any]) -> tuple[str, Dict[str, Any]]:
    goal_title = params.get("goal_title", "Untitled research goal")
    goal_description = params.get("goal_description", goal_title)
    domain_str = params.get("domain", "general")
    try:
        domain = DomainType(domain_str)
    except ValueError:
        domain = DomainType.GENERAL

    result = await pipeline_orchestrator.run_full_cycle(
        goal_title=goal_title,
        goal_description=goal_description,
        domain=domain,
        auto_approve_hypothesis=True,
    )

    if result.get("status") == "completed":
        reply = (
            f"Started and completed a discovery cycle for \"{goal_title}\". "
            f"Hypothesis supported: {result.get('hypothesis_supported')}. "
            f"Composite reward: {result.get('composite_reward')}. "
            f"{result.get('critic_feedback', '')}"
        )
    elif result.get("status") == "awaiting_human_approval":
        reply = (
            f"I generated hypothesis candidates for \"{goal_title}\" and I'm "
            f"waiting on your approval before running the experiment. "
            f"Hypothesis ID: {result.get('hypothesis_id')}."
        )
    else:
        reply = f"The pipeline hit an issue at the {result.get('stage')} stage: {result.get('error')}"

    return reply, result


async def _handle_query_status() -> tuple[str, Dict[str, Any]]:
    health = await self_healing_service.get_health_summary()
    n_issues = len(health.get("agent_issues", []))
    if n_issues == 0:
        reply = "All agents are healthy and circuit breakers are closed. System is operating normally."
    else:
        reply = f"I found {n_issues} agent health issue(s) — self-healing is actively monitoring and remediating."
    return reply, health


async def _handle_domain_summary(params: Dict[str, Any]) -> tuple[str, Dict[str, Any]]:
    domain = params.get("domain", "general")
    summary = await knowledge_graph_service.get_domain_summary(domain)
    h_count = summary.get("hypothesis_count", 0)
    e_count = summary.get("experiment_count", 0)
    d_count = summary.get("discovery_count", 0)
    reply = (
        f"In the {domain} domain: {h_count} hypotheses proposed, {e_count} experiments run, "
        f"{d_count} significant discoveries recorded so far."
    )
    return reply, summary


async def _handle_general(message: str, history: list) -> str:
    history_text = "\n".join(f"{h.role}: {h.content}" for h in history[-6:])
    raw = await llm_service.complete_json(
        system_prompt=(
            "You are AutoLab-X's conversational assistant — a self-evolving "
            "multi-agent autonomous research system. Answer the researcher's "
            "question helpfully and concisely. Respond with ONLY JSON: "
            '{"reply": "..."}'
        ),
        user_prompt=f"Conversation so far:\n{history_text}\n\nUser: {message}",
        temperature=0.4,
    )
    try:
        parsed = _safe_parse(raw)
        return parsed.get("reply", "I'm here to help with AutoLab-X research operations.")
    except LLMParsingError:
        return "I'm here to help with AutoLab-X research operations — could you rephrase that?"


def _suggest_followups(intent: str) -> list[str]:
    mapping = {
        "start_experiment": [
            "What's the status of that experiment?",
            "Show me the domain summary.",
        ],
        "query_status": ["Trigger a manual health scan.", "Show me agent execution logs."],
        "query_domain_summary": ["Start a new experiment in this domain."],
        "general": ["Start a new research goal.", "What's the current system status?"],
    }
    return mapping.get(intent, [])