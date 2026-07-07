from datetime import UTC, datetime, timedelta

import pytest

from nexus.application.llm.health_monitor import ProviderHealthMonitor


class _FakeClock:
    def __init__(self, start: datetime) -> None:
        self._now = start

    def __call__(self) -> datetime:
        return self._now

    def advance(self, seconds: float) -> None:
        self._now += timedelta(seconds=seconds)


def _monitor(**kwargs) -> tuple[ProviderHealthMonitor, _FakeClock]:
    clock = _FakeClock(datetime(2026, 1, 1, tzinfo=UTC))
    monitor = ProviderHealthMonitor(clock=clock, **kwargs)
    return monitor, clock


def test_new_provider_has_zeroed_metrics() -> None:
    monitor, _clock = _monitor()

    metrics = monitor.get_metrics("ollama")

    assert metrics.total_requests == 0
    assert metrics.average_latency_seconds == 0.0


def test_record_success_updates_metrics() -> None:
    monitor, clock = _monitor()

    monitor.record_success("ollama", 0.2)
    monitor.record_success("ollama", 0.4)

    metrics = monitor.get_metrics("ollama")
    assert metrics.total_requests == 2
    assert metrics.successful_requests == 2
    assert metrics.average_latency_seconds == pytest.approx(0.3)
    assert metrics.last_success == clock()
    assert metrics.consecutive_failures == 0


def test_record_failure_updates_metrics_and_increments_consecutive_failures() -> None:
    monitor, clock = _monitor()

    monitor.record_failure("ollama")
    monitor.record_failure("ollama")

    metrics = monitor.get_metrics("ollama")
    assert metrics.total_requests == 2
    assert metrics.failed_requests == 2
    assert metrics.consecutive_failures == 2
    assert metrics.last_failure == clock()


def test_success_after_failures_resets_consecutive_failures() -> None:
    monitor, _clock = _monitor()

    monitor.record_failure("ollama")
    monitor.record_failure("ollama")
    monitor.record_success("ollama", 0.1)

    assert monitor.get_metrics("ollama").consecutive_failures == 0


def test_unknown_provider_is_healthy_by_default() -> None:
    monitor, _clock = _monitor()

    assert monitor.is_healthy("never-seen") is True


def test_stays_healthy_below_the_unhealthy_threshold() -> None:
    monitor, _clock = _monitor(unhealthy_threshold=3)

    monitor.record_failure("ollama")
    monitor.record_failure("ollama")

    assert monitor.is_healthy("ollama") is True


def test_becomes_unhealthy_at_the_threshold() -> None:
    monitor, _clock = _monitor(unhealthy_threshold=3, cooldown_seconds=30.0)

    for _ in range(3):
        monitor.record_failure("ollama")

    assert monitor.is_healthy("ollama") is False


def test_recovers_automatically_after_the_cooldown_elapses() -> None:
    monitor, clock = _monitor(unhealthy_threshold=3, cooldown_seconds=30.0)

    for _ in range(3):
        monitor.record_failure("ollama")
    assert monitor.is_healthy("ollama") is False

    clock.advance(29.9)
    assert monitor.is_healthy("ollama") is False

    clock.advance(0.2)
    assert monitor.is_healthy("ollama") is True


def test_metrics_are_tracked_independently_per_provider() -> None:
    monitor, _clock = _monitor(unhealthy_threshold=1)

    monitor.record_failure("ollama")

    assert monitor.is_healthy("ollama") is False
    assert monitor.is_healthy("openai") is True
    assert monitor.get_metrics("openai").total_requests == 0
