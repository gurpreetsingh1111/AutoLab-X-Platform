"""
AutoLab-X :: Resilience Utilities
Retry with exponential backoff, circuit breaker, and timeout wrappers.
These underpin the self-healing service and every agent's LLM/tool calls.
"""

from __future__ import annotations

import asyncio
import functools
import random
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Coroutine, Optional, Type, TypeVar

from app.core.exceptions import CircuitBreakerOpenError, MaxRetriesExceededError
from app.core.logging import get_logger

log = get_logger(__name__)

T = TypeVar("T")


# ── Retry with exponential backoff + jitter ────────────────────────────────────
def async_retry(
    max_retries: int = 3,
    base_delay: float = 2.0,
    max_delay: float = 30.0,
    exponential_base: float = 2.0,
    jitter: bool = True,
    retry_on: tuple[Type[Exception], ...] = (Exception,),
    on_retry: Optional[Callable[[int, Exception], None]] = None,
):
    """
    Decorator for async functions: retries with exponential backoff + jitter.

    Usage::
        @async_retry(max_retries=3, retry_on=(LLMException,))
        async def call_llm(...): ...
    """

    def decorator(func: Callable[..., Coroutine[Any, Any, T]]) -> Callable[..., Coroutine[Any, Any, T]]:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> T:
            last_exc: Optional[Exception] = None
            for attempt in range(1, max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except retry_on as exc:
                    last_exc = exc
                    if attempt == max_retries:
                        break
                    delay = min(base_delay * (exponential_base ** (attempt - 1)), max_delay)
                    if jitter:
                        delay *= 0.5 + random.random()
                    log.warning(
                        "resilience.retry",
                        function=func.__name__,
                        attempt=attempt,
                        max_retries=max_retries,
                        delay_seconds=round(delay, 2),
                        error=str(exc),
                    )
                    if on_retry:
                        on_retry(attempt, exc)
                    await asyncio.sleep(delay)

            raise MaxRetriesExceededError(
                f"{func.__name__} failed after {max_retries} attempts",
                details={"last_error": str(last_exc)},
            ) from last_exc

        return wrapper

    return decorator


# ── Circuit Breaker ─────────────────────────────────────────────────────────────
class CircuitState(str, Enum):
    CLOSED = "closed"        # normal operation
    OPEN = "open"             # failing — reject calls immediately
    HALF_OPEN = "half_open"   # probing whether the dependency recovered


@dataclass
class CircuitBreaker:
    """
    Per-dependency circuit breaker (e.g. one per external LLM provider,
    one per robotic executor endpoint).
    """

    name: str
    failure_threshold: int = 5
    reset_timeout_seconds: int = 60
    half_open_max_calls: int = 1

    _state: CircuitState = field(default=CircuitState.CLOSED, init=False)
    _failure_count: int = field(default=0, init=False)
    _last_failure_time: float = field(default=0.0, init=False)
    _half_open_calls: int = field(default=0, init=False)

    @property
    def state(self) -> CircuitState:
        if self._state == CircuitState.OPEN:
            elapsed = time.monotonic() - self._last_failure_time
            if elapsed >= self.reset_timeout_seconds:
                self._state = CircuitState.HALF_OPEN
                self._half_open_calls = 0
                log.info("circuit_breaker.half_open", name=self.name)
        return self._state

    def _record_success(self) -> None:
        if self._state == CircuitState.HALF_OPEN:
            log.info("circuit_breaker.closed", name=self.name)
        self._state = CircuitState.CLOSED
        self._failure_count = 0

    def _record_failure(self) -> None:
        self._failure_count += 1
        self._last_failure_time = time.monotonic()
        if self._failure_count >= self.failure_threshold:
            if self._state != CircuitState.OPEN:
                log.error(
                    "circuit_breaker.opened",
                    name=self.name,
                    failure_count=self._failure_count,
                )
            self._state = CircuitState.OPEN

    async def call(self, func: Callable[..., Coroutine[Any, Any, T]], *args: Any, **kwargs: Any) -> T:
        current_state = self.state

        if current_state == CircuitState.OPEN:
            raise CircuitBreakerOpenError(
                f"Circuit '{self.name}' is open — dependency unavailable.",
                details={"failure_count": self._failure_count},
            )

        if current_state == CircuitState.HALF_OPEN and self._half_open_calls >= self.half_open_max_calls:
            raise CircuitBreakerOpenError(
                f"Circuit '{self.name}' is half-open and probing — try again shortly.",
            )

        if current_state == CircuitState.HALF_OPEN:
            self._half_open_calls += 1

        try:
            result = await func(*args, **kwargs)
            self._record_success()
            return result
        except Exception:
            self._record_failure()
            raise

    def reset(self) -> None:
        """Manual reset (used by self-healing service after remediation)."""
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._half_open_calls = 0
        log.info("circuit_breaker.manual_reset", name=self.name)


class CircuitBreakerRegistry:
    """Global registry so the same breaker instance is reused across calls."""

    _breakers: dict[str, CircuitBreaker] = {}

    @classmethod
    def get(
        cls,
        name: str,
        failure_threshold: int = 5,
        reset_timeout_seconds: int = 60,
    ) -> CircuitBreaker:
        if name not in cls._breakers:
            cls._breakers[name] = CircuitBreaker(
                name=name,
                failure_threshold=failure_threshold,
                reset_timeout_seconds=reset_timeout_seconds,
            )
        return cls._breakers[name]

    @classmethod
    def all_states(cls) -> dict[str, str]:
        return {name: cb.state.value for name, cb in cls._breakers.items()}


# ── Timeout wrapper ─────────────────────────────────────────────────────────────
async def with_timeout(coro: Coroutine[Any, Any, T], seconds: float, op_name: str = "operation") -> T:
    """Run a coroutine with a hard timeout, raising asyncio.TimeoutError on overrun."""
    try:
        return await asyncio.wait_for(coro, timeout=seconds)
    except asyncio.TimeoutError:
        log.error("resilience.timeout", operation=op_name, timeout_seconds=seconds)
        raise