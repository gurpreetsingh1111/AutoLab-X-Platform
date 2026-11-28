"""
AutoLab-X :: Evolution Agent
The self-evolution engine. After every experiment completes, this agent:
  1. Computes a composite scalar reward from the Critic Agent's components.
  2. Builds the current system-state observation (recent history).
  3. Records the (observation, action, reward) transition for PPO.
  4. Periodically triggers PPO training and checkpointing.
  5. Predicts the NEXT research strategy action, which the orchestrator
     feeds back into the Scientist/Planner agents to bias their next
     proposal — this is the literal "self-evolving" feedback loop.

Unlike other agents, the Evolution Agent does not call an LLM for its core
function (reward shaping + PPO is numerical), but DOES use the LLM to
produce a short, human-readable rationale for what strategy changed and why
— useful for the Human-AI collaboration / chat interface.
"""

from __future__ import annotations

from typing import Any, Dict, List
from uuid import UUID

import numpy as np
from pydantic import BaseModel, Field

from app.agents.base_agent import AgentExecutionContext, BaseAgent
from app.core.logging import get_logger
from app.database.models import AgentRole, DomainType
from app.services.knowledge_graph_service import knowledge_graph_service
from app.services.ppo_service import ResearchAction, build_observation, ppo_service

log = get_logger(__name__)

_DOMAIN_ORDER: List[DomainType] = [
    DomainType.ORGANIC_SYNTHESIS,
    DomainType.MATERIAL_SCIENCE,
    DomainType.DRUG_DISCOVERY,
    DomainType.CLIMATE_CHEMISTRY,
    DomainType.SEMICONDUCTOR,
    DomainType.BIOTECHNOLOGY,
    DomainType.GENERAL,
]


class EvolutionRationale(BaseModel):
    strategy_summary: str
    what_changed: str
    confidence_in_shift: float = Field(ge=0.0, le=1.0)


class EvolutionAgent(BaseAgent[EvolutionRationale]):
    """
    Role: close the self-evolution loop. Computes reward, drives PPO,
    and produces the next strategy bias for upstream agents.
    """

    role = AgentRole.EVOLUTION
    output_schema = EvolutionRationale
    name = "evolution-agent-v1"

    REWARD_WEIGHTS = {"success": 0.5, "novelty": 0.3, "efficiency": 0.2}

    def capabilities(self) -> List[str]:
        return ["reward_shaping", "ppo_policy_update", "strategy_evolution"]

    def build_prompt(self, context: AgentExecutionContext, **kwargs: Any) -> tuple[str, str]:
        composite_reward: float = kwargs["composite_reward"]
        action: ResearchAction = kwargs["action"]
        domain: str = kwargs.get("domain", "general")

        system_prompt = (
            "You are the Evolution Agent inside AutoLab-X. You explain, in "
            "plain language, how the system's research strategy is adapting "
            "based on recent experiment outcomes — for a human scientist "
            "monitoring the system. Be concise and concrete (2-4 sentences).\n\n"
            f"Output schema (JSON):\n{EvolutionRationale.model_json_schema()}"
        )

        user_prompt = (
            f"Domain: {domain}\n"
            f"Latest composite reward: {composite_reward:.3f}\n"
            f"Updated strategy action: novelty_bias={action.novelty_bias:.2f}, "
            f"risk_tolerance={action.risk_tolerance:.2f}, "
            f"parameter_intensity={action.parameter_intensity:.2f}, "
            f"exploration_breadth={action.exploration_breadth:.2f}, "
            f"confidence_threshold={action.confidence_threshold:.2f}\n\n"
            "Summarise the current strategy and what shifted as a result of "
            "recent experiment feedback."
        )

        return system_prompt, user_prompt

    def compute_composite_reward(
        self, success_score: float, novelty_score: float, efficiency_score: float
    ) -> float:
        """
        Combine Critic Agent's 0-10 reward components into a single scalar,
        normalised to a PPO-friendly range. Weights are tunable via
        REWARD_WEIGHTS and reflect AutoLab-X's research priorities: we value
        genuine scientific success most, novelty second, raw efficiency
        least (we'd rather be right than fast).
        """
        normalised = (
            self.REWARD_WEIGHTS["success"] * (success_score / 10.0)
            + self.REWARD_WEIGHTS["novelty"] * (novelty_score / 10.0)
            + self.REWARD_WEIGHTS["efficiency"] * (efficiency_score / 10.0)
        )
        # Map [0, 1] -> [-1, 1] so PPO sees a balanced reward signal
        return round((normalised * 2.0) - 1.0, 4)

    async def evolve(
        self,
        context: AgentExecutionContext,
        domain: DomainType,
        success_score: float,
        novelty_score: float,
        efficiency_score: float,
        agent_error_rate: float,
        iteration_count: int,
    ) -> Dict[str, Any]:
        """
        Primary entry point, called by the pipeline orchestrator once the
        Critic Agent's evaluation is available. Returns the next strategy
        action plus a human-readable rationale.
        """
        composite_reward = self.compute_composite_reward(success_score, novelty_score, efficiency_score)

        history = await knowledge_graph_service.get_historical_metric_values(
            domain=domain.value, metric_name="reward", limit=30
        )
        recent_rewards = (history + [composite_reward])[-30:]

        domain_one_hot = [1.0 if d == domain else 0.0 for d in _DOMAIN_ORDER]
        observation = build_observation(
            recent_rewards=recent_rewards,
            recent_success_rates=[success_score / 10.0],
            recent_novelty_scores=[novelty_score / 10.0],
            recent_efficiency_scores=[efficiency_score / 10.0],
            domain_one_hot=domain_one_hot,
            agent_error_rate=agent_error_rate,
            iteration_count=iteration_count,
        )

        # Predict the action that WOULD have been recommended for this state
        # (used as the "action taken" for this transition in on-policy terms)
        predicted_action = ppo_service.predict_research_action(observation)
        ppo_service.record_transition(observation, predicted_action.to_array(), composite_reward)

        training_metrics = await ppo_service.train_on_buffer(min_transitions=32)
        if training_metrics:
            await knowledge_graph_service.get_domain_summary(domain.value)  # warm cache / sanity touch
            log.info("evolution_agent.ppo_trained", **training_metrics)

        # Predict the NEXT action with the (possibly just-updated) policy
        next_action = ppo_service.predict_research_action(observation)

        rationale_result = await self.run(
            context,
            composite_reward=composite_reward,
            action=next_action,
            domain=domain.value,
        )

        rationale = (
            rationale_result.data.model_dump()
            if rationale_result.success and rationale_result.data
            else {
                "strategy_summary": "Strategy update computed; narrative summary unavailable.",
                "what_changed": "",
                "confidence_in_shift": 0.0,
            }
        )

        return {
            "composite_reward": composite_reward,
            "next_action": next_action.__dict__,
            "training_metrics": training_metrics,
            "rationale": rationale,
            "replay_buffer_size": ppo_service.replay_buffer_size(),
        }


evolution_agent = EvolutionAgent()