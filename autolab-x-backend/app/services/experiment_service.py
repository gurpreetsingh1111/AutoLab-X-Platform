"""
AutoLab-X :: Experiment Execution Service
Owns the actual "running" of an experiment step. Today this is a virtual/
simulated execution backend (deterministic-with-noise, domain-aware) so the
full closed loop works without hardware. The interface (`ExecutionBackend`)
is designed so a real robotic/lab backend (ROS2, Opentrons, etc.) can be
dropped in later without touching the Executor Agent or anything upstream.
"""

from __future__ import annotations

import abc
import asyncio
import math
import random
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional

from app.core.exceptions import ExperimentExecutionFailedError
from app.core.logging import get_logger
from app.core.settings import settings
from app.database.models import DomainType

log = get_logger(__name__)


@dataclass
class StepExecutionResult:
    success: bool
    output: Dict[str, Any]
    duration_ms: float
    error_message: Optional[str] = None


class ExecutionBackend(abc.ABC):
    """Strategy interface — swap in a real hardware backend without changing callers."""

    @abc.abstractmethod
    async def execute_step(
        self, action_type: str, parameters: Dict[str, Any], domain: DomainType
    ) -> StepExecutionResult:
        raise NotImplementedError


class VirtualLabBackend(ExecutionBackend):
    """
    Simulated execution backend.

    Models a noisy, domain-flavoured measurement process so the rest of the
    pipeline (Critic anomaly detection, PPO reward shaping, KG storage) has
    realistic signal to work with, instead of pure random noise.
    """

    # Domain-specific "ground truth" response curves — purely illustrative,
    # designed to give PPO something non-trivial to learn against over time.
    _DOMAIN_BASELINES: Dict[DomainType, Dict[str, float]] = {
        DomainType.MATERIAL_SCIENCE: {"energy_density": 280.0, "stability": 0.7, "conductivity": 0.55},
        DomainType.ORGANIC_SYNTHESIS: {"yield_pct": 62.0, "purity_pct": 88.0, "reaction_rate": 0.4},
        DomainType.DRUG_DISCOVERY: {"binding_affinity": 0.45, "toxicity_score": 0.25, "selectivity": 0.6},
        DomainType.CLIMATE_CHEMISTRY: {"co2_capture_rate": 0.33, "regeneration_energy": 1.8},
        DomainType.SEMICONDUCTOR: {"carrier_mobility": 150.0, "defect_density": 0.08},
        DomainType.BIOTECHNOLOGY: {"expression_level": 0.5, "viability_pct": 80.0},
        DomainType.GENERAL: {"primary_metric": 0.5},
    }

    async def execute_step(
        self, action_type: str, parameters: Dict[str, Any], domain: DomainType
    ) -> StepExecutionResult:
        start = time.perf_counter()

        # Simulate realistic latency (network/instrument/compute time)
        latency_s = random.uniform(
            settings.SIM_LATENCY_MS_MIN / 1000, settings.SIM_LATENCY_MS_MAX / 1000
        )
        await asyncio.sleep(min(latency_s, 0.05))  # capped for dev-loop speed; real latency logged below

        try:
            output = self._simulate_measurement(action_type, parameters, domain)
            duration_ms = (time.perf_counter() - start) * 1000 + latency_s * 1000
            return StepExecutionResult(success=True, output=output, duration_ms=duration_ms)
        except Exception as exc:  # noqa: BLE001
            duration_ms = (time.perf_counter() - start) * 1000
            log.error("virtual_lab.step_failed", action_type=action_type, error=str(exc))
            return StepExecutionResult(
                success=False, output={}, duration_ms=duration_ms, error_message=str(exc)
            )

    def _simulate_measurement(
        self, action_type: str, parameters: Dict[str, Any], domain: DomainType
    ) -> Dict[str, Any]:
        baselines = self._DOMAIN_BASELINES.get(domain, self._DOMAIN_BASELINES[DomainType.GENERAL])

        if action_type in ("prepare_material", "control_check"):
            return {
                "status": "prepared",
                "parameters_applied": parameters,
                "checksum": abs(hash(frozenset(parameters.items()))) % (10**8),
            }

        if action_type in ("run_simulation", "measure"):
            results: Dict[str, Any] = {}
            for metric, baseline in baselines.items():
                # Parameter "intensity" nudges the simulated outcome — gives PPO
                # and the experiment design loop a real (if synthetic) signal.
                modifier = self._parameter_modifier(parameters)
                noise = random.gauss(0, settings.SIM_NOISE_STD * baseline)
                value = baseline * (1 + modifier) + noise
                results[metric] = round(max(value, 0.0), 4)

            success_rate = random.uniform(settings.SIM_MIN_SUCCESS_RATE, settings.SIM_MAX_SUCCESS_RATE)
            results["success_probability"] = round(success_rate, 4)
            return results

        if action_type == "analyze":
            return {
                "analysis": "completed",
                "summary_stats": {
                    "n_observations": parameters.get("n_observations", 1),
                },
            }

        # Unknown action types still "succeed" with a generic ack — the
        # Critic Agent / self-healing service flags low-information steps.
        return {"status": "executed", "note": f"No specific simulator for '{action_type}'"}

    @staticmethod
    def _parameter_modifier(parameters: Dict[str, Any]) -> float:
        """
        Map arbitrary numeric parameters onto a bounded modifier in [-0.3, 0.3]
        using a smooth saturating function, so larger/odder inputs don't blow
        up the simulated outcome.
        """
        numeric_values = [v for v in parameters.values() if isinstance(v, (int, float))]
        if not numeric_values:
            return 0.0
        avg = sum(numeric_values) / len(numeric_values)
        return 0.3 * math.tanh(avg / 100.0)


class ExperimentExecutionService:
    """
    Facade used by the Executor Agent. Delegates to the configured backend
    (virtual today; pluggable to real hardware later).
    """

    def __init__(self, backend: Optional[ExecutionBackend] = None) -> None:
        self.backend: ExecutionBackend = backend or VirtualLabBackend()

    def set_backend(self, backend: ExecutionBackend) -> None:
        """Swap execution backend at runtime (e.g. switch to RealRobotBackend)."""
        self.backend = backend
        log.info("experiment_service.backend_swapped", backend=type(backend).__name__)

    async def run_step(
        self, action_type: str, parameters: Dict[str, Any], domain: DomainType
    ) -> StepExecutionResult:
        try:
            return await self.backend.execute_step(action_type, parameters, domain)
        except Exception as exc:  # noqa: BLE001
            raise ExperimentExecutionFailedError(
                f"Backend execution failed for action '{action_type}': {exc}"
            ) from exc


experiment_execution_service = ExperimentExecutionService()