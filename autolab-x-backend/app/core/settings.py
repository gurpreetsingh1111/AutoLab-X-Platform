"""
AutoLab-X :: Configuration Management
Enterprise-grade settings using Pydantic BaseSettings with full env var support.
Single source of truth for every tunable parameter in the system.
"""

from __future__ import annotations

from enum import Enum
from functools import lru_cache
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(str, Enum):
    DEVELOPMENT = "development"
    TESTING = "testing"
    PRODUCTION = "production"


class LLMProvider(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    OLLAMA = "ollama"


class Settings(BaseSettings):
    """Centralised settings — override any field via environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # ── Application ────────────────────────────────────────────────────────────
    APP_NAME: str = "AutoLab-X"
    APP_VERSION: str = "1.0.0"
    AUTOLAB_ENV: Environment = Environment.DEVELOPMENT
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    SECRET_KEY: str = Field(default="change-me-in-production-32chars!!")

    # ── API Server ─────────────────────────────────────────────────────────────
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 4
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    API_V1_PREFIX: str = "/api/v1"
    REQUEST_TIMEOUT_SECONDS: int = 120

    # ── PostgreSQL ─────────────────────────────────────────────────────────────
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "autolab"
    POSTGRES_PASSWORD: str = "autolab_secret"
    POSTGRES_DB: str = "autolab_x"
    POSTGRES_POOL_SIZE: int = 20
    POSTGRES_MAX_OVERFLOW: int = 10
    POSTGRES_POOL_TIMEOUT: int = 30

    @property
    def postgres_dsn(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def postgres_dsn_sync(self) -> str:
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # ── Neo4j ──────────────────────────────────────────────────────────────────
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "autolab_neo4j"
    NEO4J_DATABASE: str = "autolab"
    NEO4J_MAX_CONNECTION_POOL_SIZE: int = 50
    NEO4J_CONNECTION_TIMEOUT: int = 30

    # ── Redis (caching + task queue + agent pub/sub) ────────────────────────────
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: Optional[str] = None
    REDIS_DB: int = 0
    REDIS_CACHE_TTL_SECONDS: int = 3600

    @property
    def redis_url(self) -> str:
        if self.REDIS_PASSWORD:
            return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    # ── LLM / AI ──────────────────────────────────────────────────────────────
    LLM_PROVIDER: LLMProvider = LLMProvider.OPENAI
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    LLM_MODEL_NAME: str = "gpt-4o"
    LLM_TEMPERATURE: float = 0.2
    LLM_MAX_TOKENS: int = 4096
    LLM_REQUEST_TIMEOUT: int = 60

    # ── PPO / Reinforcement Learning ──────────────────────────────────────────
    PPO_LEARNING_RATE: float = 3e-4
    PPO_N_STEPS: int = 2048
    PPO_BATCH_SIZE: int = 64
    PPO_N_EPOCHS: int = 10
    PPO_GAMMA: float = 0.99
    PPO_GAE_LAMBDA: float = 0.95
    PPO_CLIP_RANGE: float = 0.2
    PPO_ENTROPY_COEF: float = 0.01
    PPO_VF_COEF: float = 0.5
    PPO_MAX_GRAD_NORM: float = 0.5
    PPO_CHECKPOINT_DIR: str = "checkpoints/ppo"
    PPO_TOTAL_TIMESTEPS: int = 1_000_000
    PPO_OBSERVATION_DIM: int = 32
    PPO_ACTION_DIM: int = 8

    # ── Knowledge Graph ────────────────────────────────────────────────────────
    KG_EMBEDDING_DIM: int = 768
    KG_SIMILARITY_THRESHOLD: float = 0.75
    KG_MAX_HOPS: int = 3
    KG_CACHE_EMBEDDINGS: bool = True

    # ── Agent Settings ─────────────────────────────────────────────────────────
    AGENT_MAX_RETRIES: int = 3
    AGENT_RETRY_DELAY_SECONDS: float = 2.0
    AGENT_TIMEOUT_SECONDS: int = 300
    AGENT_MEMORY_WINDOW: int = 10  # last N interactions in context

    # ── Self-Healing ───────────────────────────────────────────────────────────
    HEALING_ENABLED: bool = True
    HEALING_ANOMALY_THRESHOLD: float = 2.5  # z-score threshold
    HEALING_ROLLBACK_WINDOW: int = 5  # look back N checkpoints
    HEALING_MAX_AUTO_RETRIES: int = 3
    HEALING_CIRCUIT_BREAKER_FAILURE_THRESHOLD: int = 5
    HEALING_CIRCUIT_BREAKER_RESET_SECONDS: int = 60

    # ── Experiment Simulation ──────────────────────────────────────────────────
    SIM_MIN_SUCCESS_RATE: float = 0.55
    SIM_MAX_SUCCESS_RATE: float = 0.95
    SIM_NOISE_STD: float = 0.05
    SIM_LATENCY_MS_MIN: int = 100
    SIM_LATENCY_MS_MAX: int = 3000

    # ── Observability ──────────────────────────────────────────────────────────
    ENABLE_METRICS: bool = True
    METRICS_PORT: int = 9090
    ENABLE_TRACING: bool = False
    JAEGER_HOST: str = "localhost"
    JAEGER_PORT: int = 6831
    SENTRY_DSN: Optional[str] = None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Returns a cached singleton Settings instance."""
    return Settings()


settings = get_settings()