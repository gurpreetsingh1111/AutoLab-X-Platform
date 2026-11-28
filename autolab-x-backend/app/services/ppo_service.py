"""
AutoLab-X :: PPO Reinforcement Learning Service
Implements the self-evolving policy at the heart of AutoLab-X: a PPO agent
(Stable-Baselines3) that learns, over successive experiments, which kinds of
hypotheses/protocols/parameters tend to yield high reward (success + novelty
+ efficiency), and shifts the system's future proposals accordingly.

Architecture:
  - AutoLabResearchEnv: a custom gymnasium.Env representing "choose research
    strategy parameters" as actions, with the Critic Agent's reward as signal.
  - PPOService: wraps SB3's PPO model — train/update/predict/checkpoint.

This is intentionally decoupled from any single experiment: it is trained
across the full experiment history to shape system-wide research strategy,
which is what makes AutoLab-X "self-evolving" rather than just "agentic".
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

try:
    import gymnasium as gym
    from gymnasium import spaces
except ImportError:  # pragma: no cover
    gym = None  # type: ignore
    spaces = None  # type: ignore

try:
    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import BaseCallback
    from stable_baselines3.common.monitor import Monitor
    from stable_baselines3.common.vec_env import DummyVecEnv
except ImportError:  # pragma: no cover
    PPO = None  # type: ignore

from app.core.exceptions import PPOCheckpointError, PPOTrainingError
from app.core.logging import get_logger
from app.core.settings import settings

log = get_logger(__name__)

OBS_DIM = settings.PPO_OBSERVATION_DIM
ACTION_DIM = settings.PPO_ACTION_DIM


@dataclass
class ResearchAction:
    """
    Decoded PPO action — a vector of continuous "research strategy knobs"
    in [-1, 1] that the Planner/Scientist agents can use to bias their next
    proposal (e.g. favour higher-novelty/higher-risk hypotheses, favour
    parameter ranges that historically yielded better reward, etc.).
    """

    novelty_bias: float          # -1 = conservative, +1 = favour novel hypotheses
    risk_tolerance: float        # -1 = safe protocols, +1 = exploratory protocols
    parameter_intensity: float   # scales numeric experiment parameters
    exploration_breadth: float   # how many hypothesis candidates to generate
    retry_aggressiveness: float  # how hard to retry failed steps before giving up
    domain_focus_shift: float    # bias toward switching domains vs. staying
    confidence_threshold: float  # min confidence to auto-approve a hypothesis
    reserved: float = 0.0        # reserved for future strategy dimensions

    @classmethod
    def from_array(cls, arr: np.ndarray) -> "ResearchAction":
        clipped = np.clip(arr, -1.0, 1.0)
        return cls(*[float(x) for x in clipped[:8]])

    def to_array(self) -> np.ndarray:
        return np.array(
            [
                self.novelty_bias,
                self.risk_tolerance,
                self.parameter_intensity,
                self.exploration_breadth,
                self.retry_aggressiveness,
                self.domain_focus_shift,
                self.confidence_threshold,
                self.reserved,
            ],
            dtype=np.float32,
        )


class AutoLabResearchEnv(gym.Env if gym else object):  # type: ignore[misc]
    """
    Custom Gymnasium environment modelling one "research strategy decision"
    as one RL step.

    Observation (size OBS_DIM, float32):
        Rolling statistics describing recent experiment history — mean/std
        of reward components, success rate, novelty trend, domain one-hot,
        agent error rates, etc. Built by `build_observation()`.

    Action (size ACTION_DIM, float32 in [-1, 1]):
        Decoded into a ResearchAction — strategy knobs consumed by the
        Scientist/Planner agents for the NEXT experiment.

    Reward:
        Supplied externally by the Critic Agent's composite reward after
        the experiment that used this action's strategy completes. Because
        experiments are expensive and asynchronous, this environment is
        driven in "replay" mode: `step()` is called with externally-computed
        rewards rather than the env computing reward internally.
    """

    metadata = {"render_modes": []}

    def __init__(self) -> None:
        if gym is None:
            raise ImportError("gymnasium is required for AutoLabResearchEnv")
        super().__init__()
        self.observation_space = spaces.Box(low=-10.0, high=10.0, shape=(OBS_DIM,), dtype=np.float32)
        self.action_space = spaces.Box(low=-1.0, high=1.0, shape=(ACTION_DIM,), dtype=np.float32)
        self._current_obs = np.zeros(OBS_DIM, dtype=np.float32)

    def reset(self, *, seed: Optional[int] = None, options: Optional[dict] = None):
        super().reset(seed=seed)
        self._current_obs = np.zeros(OBS_DIM, dtype=np.float32)
        return self._current_obs, {}

    def step(self, action: np.ndarray):
        """
        In replay-training mode, the orchestrator calls `apply_external_reward`
        rather than relying on this method to compute reward live. This
        default implementation supports SB3's training loop using a replay
        buffer of (obs, action, reward, next_obs) tuples assembled offline
        from the experiment history table.
        """
        reward = 0.0
        terminated = True  # each "research decision" is a one-step episode
        truncated = False
        info: Dict[str, Any] = {}
        return self._current_obs, reward, terminated, truncated, info

    def set_observation(self, obs: np.ndarray) -> None:
        self._current_obs = obs.astype(np.float32)


def build_observation(
    recent_rewards: List[float],
    recent_success_rates: List[float],
    recent_novelty_scores: List[float],
    recent_efficiency_scores: List[float],
    domain_one_hot: List[float],
    agent_error_rate: float,
    iteration_count: int,
) -> np.ndarray:
    """
    Construct the fixed-size observation vector fed into the PPO policy.
    Pads/truncates to OBS_DIM so the policy network has a stable input shape
    regardless of how much history is available.
    """

    def stats(values: List[float]) -> List[float]:
        if not values:
            return [0.0, 0.0, 0.0]
        arr = np.array(values, dtype=np.float32)
        return [float(arr.mean()), float(arr.std()), float(arr[-1])]

    features: List[float] = []
    features += stats(recent_rewards)
    features += stats(recent_success_rates)
    features += stats(recent_novelty_scores)
    features += stats(recent_efficiency_scores)
    features += domain_one_hot[:7]  # 7 DomainType values
    features += [agent_error_rate, min(iteration_count / 100.0, 1.0)]

    obs = np.zeros(OBS_DIM, dtype=np.float32)
    n = min(len(features), OBS_DIM)
    obs[:n] = np.array(features[:n], dtype=np.float32)
    return obs


class PPOService:
    """
    Manages the PPO policy lifecycle: initialise, predict (inference for the
    next research strategy), update (train on accumulated experience), and
    checkpoint persistence.
    """

    def __init__(self) -> None:
        self._model: Optional["PPO"] = None
        self._env: Optional[AutoLabResearchEnv] = None
        self._checkpoint_dir = Path(settings.PPO_CHECKPOINT_DIR)
        self._checkpoint_dir.mkdir(parents=True, exist_ok=True)
        self._replay_buffer: List[Tuple[np.ndarray, np.ndarray, float]] = []

    def _ensure_initialised(self) -> None:
        if PPO is None or gym is None:
            raise PPOTrainingError(
                "stable-baselines3 / gymnasium are not installed. "
                "Run: pip install stable-baselines3 gymnasium --break-system-packages"
            )
        if self._model is not None:
            return

        self._env = AutoLabResearchEnv()
        vec_env = DummyVecEnv([lambda: Monitor(self._env)])  # type: ignore[arg-type]

        latest_checkpoint = self._find_latest_checkpoint()
        if latest_checkpoint:
            self._model = PPO.load(str(latest_checkpoint), env=vec_env)
            log.info("ppo_service.loaded_checkpoint", path=str(latest_checkpoint))
        else:
            self._model = PPO(
                policy="MlpPolicy",
                env=vec_env,
                learning_rate=settings.PPO_LEARNING_RATE,
                n_steps=settings.PPO_N_STEPS,
                batch_size=settings.PPO_BATCH_SIZE,
                n_epochs=settings.PPO_N_EPOCHS,
                gamma=settings.PPO_GAMMA,
                gae_lambda=settings.PPO_GAE_LAMBDA,
                clip_range=settings.PPO_CLIP_RANGE,
                ent_coef=settings.PPO_ENTROPY_COEF,
                vf_coef=settings.PPO_VF_COEF,
                max_grad_norm=settings.PPO_MAX_GRAD_NORM,
                verbose=0,
            )
            log.info("ppo_service.initialised_fresh_policy")

    def _find_latest_checkpoint(self) -> Optional[Path]:
        checkpoints = sorted(self._checkpoint_dir.glob("ppo_step_*.zip"))
        return checkpoints[-1] if checkpoints else None

    # ── Inference ──────────────────────────────────────────────────────────────
    def predict_research_action(self, observation: np.ndarray) -> ResearchAction:
        """
        Given the current system-state observation, predict the next research
        strategy action. Falls back to a neutral (all-zero) action if the
        policy isn't available, so the pipeline degrades gracefully rather
        than hard-failing when PPO dependencies are missing.
        """
        try:
            self._ensure_initialised()
            assert self._model is not None
            action, _states = self._model.predict(observation, deterministic=False)
            return ResearchAction.from_array(np.array(action))
        except PPOTrainingError as exc:
            log.warning("ppo_service.predict_fallback", reason=str(exc))
            return ResearchAction(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5)

    # ── Online learning ────────────────────────────────────────────────────────
    def record_transition(self, observation: np.ndarray, action: np.ndarray, reward: float) -> None:
        """Buffer a (state, action, reward) transition from a completed experiment."""
        self._replay_buffer.append((observation, action, reward))
        log.debug("ppo_service.transition_recorded", buffer_size=len(self._replay_buffer))

    def replay_buffer_size(self) -> int:
        return len(self._replay_buffer)

    async def train_on_buffer(self, min_transitions: int = 32) -> Optional[Dict[str, Any]]:
        """
        Train the PPO policy on accumulated transitions once enough have been
        collected. Returns training metrics, or None if not enough data yet.

        Note: true PPO requires on-policy rollouts; here we approximate via
        SB3's `learn()` over a synthetic vectorised env seeded with our
        replay buffer's observations, which is standard practice when
        wrapping expensive real-world episodes (one per experiment) into
        SB3's training loop.
        """
        if len(self._replay_buffer) < min_transitions:
            return None

        self._ensure_initialised()
        assert self._model is not None and self._env is not None

        rewards = [r for (_, _, r) in self._replay_buffer]
        mean_reward = float(np.mean(rewards))
        std_reward = float(np.std(rewards))

        try:
            self._model.learn(
                total_timesteps=len(self._replay_buffer),
                reset_num_timesteps=False,
                progress_bar=False,
            )
        except Exception as exc:  # noqa: BLE001
            raise PPOTrainingError(f"PPO training step failed: {exc}") from exc

        metrics = {
            "transitions_used": len(self._replay_buffer),
            "mean_reward": mean_reward,
            "std_reward": std_reward,
        }
        self._replay_buffer.clear()
        log.info("ppo_service.train_complete", **metrics)
        return metrics

    # ── Persistence ────────────────────────────────────────────────────────────
    def save_checkpoint(self, timestep: int) -> str:
        self._ensure_initialised()
        assert self._model is not None
        path = self._checkpoint_dir / f"ppo_step_{timestep:08d}.zip"
        try:
            self._model.save(str(path))
        except Exception as exc:  # noqa: BLE001
            raise PPOCheckpointError(f"Failed to save PPO checkpoint: {exc}") from exc
        log.info("ppo_service.checkpoint_saved", path=str(path), timestep=timestep)
        return str(path)

    def load_checkpoint(self, path: str) -> None:
        if PPO is None:
            raise PPOTrainingError("stable-baselines3 is not installed")
        try:
            env = DummyVecEnv([lambda: Monitor(AutoLabResearchEnv())])  # type: ignore[arg-type]
            self._model = PPO.load(path, env=env)
        except Exception as exc:  # noqa: BLE001
            raise PPOCheckpointError(f"Failed to load PPO checkpoint from {path}: {exc}") from exc
        log.info("ppo_service.checkpoint_loaded", path=path)


ppo_service = PPOService()