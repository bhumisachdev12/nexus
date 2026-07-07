from collections import defaultdict
from collections.abc import Callable
from datetime import UTC, datetime

from nexus.core.entities.provider import ProviderMetrics

DEFAULT_UNHEALTHY_THRESHOLD = 3
DEFAULT_COOLDOWN_SECONDS = 30.0


class ProviderHealthMonitor:
    """Tracks per-provider request outcomes and decides healthy/unhealthy.

    A provider becomes unhealthy after `unhealthy_threshold` *consecutive*
    failures, and automatically becomes eligible again once `cooldown_seconds`
    has elapsed since its last failure (a simple circuit breaker — no manual
    reset needed). `clock` is injectable so tests can control elapsed time
    without real sleeps.
    """

    def __init__(
        self,
        *,
        unhealthy_threshold: int = DEFAULT_UNHEALTHY_THRESHOLD,
        cooldown_seconds: float = DEFAULT_COOLDOWN_SECONDS,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._metrics: dict[str, ProviderMetrics] = defaultdict(ProviderMetrics)
        self._unhealthy_threshold = unhealthy_threshold
        self._cooldown_seconds = cooldown_seconds
        self._clock = clock

    def get_metrics(self, name: str) -> ProviderMetrics:
        return self._metrics[name]

    def record_success(self, name: str, latency_seconds: float) -> None:
        metrics = self._metrics[name]
        metrics.total_requests += 1
        metrics.successful_requests += 1
        metrics.total_latency_seconds += latency_seconds
        metrics.last_success = self._clock()
        metrics.consecutive_failures = 0

    def record_failure(self, name: str) -> None:
        metrics = self._metrics[name]
        metrics.total_requests += 1
        metrics.failed_requests += 1
        metrics.last_failure = self._clock()
        metrics.consecutive_failures += 1

    def is_healthy(self, name: str) -> bool:
        metrics = self._metrics.get(name)
        if metrics is None or metrics.consecutive_failures < self._unhealthy_threshold:
            return True
        if metrics.last_failure is None:
            return True
        elapsed = (self._clock() - metrics.last_failure).total_seconds()
        return elapsed >= self._cooldown_seconds
