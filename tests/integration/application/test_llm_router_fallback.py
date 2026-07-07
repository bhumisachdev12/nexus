from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from nexus.application.llm.health_monitor import ProviderHealthMonitor
from nexus.application.llm.provider_registry import ProviderRegistry
from nexus.application.llm.router import LLMRouter
from nexus.application.llm.routing.strategies import FallbackChainStrategy
from nexus.core.entities.conversation import Message, Role
from nexus.core.entities.provider import ProviderInfo, ProviderType
from tests.fakes.llm_provider import FakeLLMProvider


class _FakeClock:
    def __init__(self) -> None:
        self.now = datetime(2026, 1, 1, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += timedelta(seconds=seconds)


class _CountingFailProvider:
    """Fails every call and records how many times it was actually invoked —
    used to prove an unhealthy provider stops being *called* at all, not
    just deprioritized.
    """

    model_name = "counting-fail"

    def __init__(self) -> None:
        self.call_count = 0

    async def chat(self, messages: list[Message]) -> str:
        self.call_count += 1
        raise RuntimeError("always fails")

    async def stream_chat(self, messages):
        self.call_count += 1
        raise RuntimeError("always fails")
        yield  # pragma: no cover - unreachable, satisfies "is an async generator"

    async def health(self):  # pragma: no cover - unused in this test
        raise AssertionError("not exercised")


def _message() -> Message:
    return Message(
        id=uuid4(),
        conversation_id=uuid4(),
        role=Role.USER,
        content="hi",
        created_at=datetime.now(UTC),
    )


def _build_stack(unhealthy_threshold: int = 2, cooldown_seconds: float = 30.0):
    clock = _FakeClock()
    monitor = ProviderHealthMonitor(
        unhealthy_threshold=unhealthy_threshold, cooldown_seconds=cooldown_seconds, clock=clock
    )
    registry = ProviderRegistry(monitor)
    flaky = _CountingFailProvider()
    backup = FakeLLMProvider(reply="backup answer")
    registry.register(
        flaky, ProviderInfo(name="flaky", provider_type=ProviderType.OLLAMA, priority=1)
    )
    registry.register(
        backup, ProviderInfo(name="backup", provider_type=ProviderType.OPENAI, priority=2)
    )
    router = LLMRouter(registry, FallbackChainStrategy(["flaky", "backup"]))
    return router, registry, flaky, backup, clock


@pytest.mark.asyncio
async def test_fallback_sequence_tries_providers_in_order_until_one_succeeds() -> None:
    router, _registry, flaky, backup, _clock = _build_stack()

    result = await router.generate([_message()])

    assert result == "backup answer"
    assert flaky.call_count == 1
    assert backup.received_messages != []


@pytest.mark.asyncio
async def test_repeated_failures_make_a_provider_unhealthy_and_it_stops_being_called() -> None:
    router, registry, flaky, _backup, _clock = _build_stack(unhealthy_threshold=2)

    await router.generate([_message()])  # flaky fails (1), backup succeeds
    await router.generate([_message()])  # flaky fails (2) -> now unhealthy
    assert flaky.call_count == 2
    assert registry.is_healthy("flaky") is False

    await router.generate([_message()])  # flaky should be skipped entirely now

    assert flaky.call_count == 2  # unchanged - never called this time


@pytest.mark.asyncio
async def test_unhealthy_provider_recovers_automatically_after_the_cooldown() -> None:
    router, registry, flaky, _backup, clock = _build_stack(
        unhealthy_threshold=2, cooldown_seconds=10.0
    )

    await router.generate([_message()])
    await router.generate([_message()])
    assert registry.is_healthy("flaky") is False

    clock.advance(10.1)

    assert registry.is_healthy("flaky") is True
    await router.generate([_message()])
    assert flaky.call_count == 3  # tried again now that its cooldown elapsed


@pytest.mark.asyncio
async def test_streaming_falls_back_through_the_full_stack() -> None:
    router, _registry, flaky, backup, _clock = _build_stack()

    chunks = [chunk async for chunk in router.stream_chat([_message()])]

    assert "".join(chunks) == "backup answer "
    assert flaky.call_count == 1
