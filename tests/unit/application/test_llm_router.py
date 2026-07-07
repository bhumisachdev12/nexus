from datetime import UTC, datetime
from uuid import uuid4

import pytest

from nexus.application.llm.provider_registry import ProviderRegistry
from nexus.application.llm.router import LLMRouter
from nexus.application.llm.routing.strategies import (
    ExplicitProviderStrategy,
    FallbackChainStrategy,
    PriorityOrderStrategy,
)
from nexus.core.entities.conversation import Message, Role
from nexus.core.entities.provider import ProviderInfo, ProviderType
from nexus.core.exceptions import (
    NoAvailableProviderError,
    ProviderAuthenticationError,
    ProviderInvalidRequestError,
    ProviderModelNotFoundError,
)
from tests.fakes.llm_provider import FakeLLMProvider


def _message(content: str = "hi") -> Message:
    return Message(
        id=uuid4(),
        conversation_id=uuid4(),
        role=Role.USER,
        content=content,
        created_at=datetime.now(UTC),
    )


def _info(name: str, priority: int = 100, is_local: bool = True) -> ProviderInfo:
    return ProviderInfo(
        name=name, provider_type=ProviderType.OLLAMA, priority=priority, is_local=is_local
    )


def _registry(**providers: FakeLLMProvider) -> ProviderRegistry:
    registry = ProviderRegistry()
    for i, (name, provider) in enumerate(providers.items()):
        registry.register(provider, _info(name, priority=i))
    return registry


@pytest.mark.asyncio
async def test_chat_returns_the_selected_providers_reply() -> None:
    registry = _registry(ollama=FakeLLMProvider(reply="hello"))
    router = LLMRouter(registry, PriorityOrderStrategy())

    result = await router.chat([_message()])

    assert result == "hello"


@pytest.mark.asyncio
async def test_successful_call_records_success_on_the_registry() -> None:
    registry = _registry(ollama=FakeLLMProvider(reply="hi"))
    router = LLMRouter(registry, PriorityOrderStrategy())

    await router.chat([_message()])

    assert registry.list_statuses()[0].metrics.successful_requests == 1


@pytest.mark.asyncio
async def test_falls_back_to_the_next_provider_on_a_retryable_failure() -> None:
    failing = FakeLLMProvider(fail_with=RuntimeError("transient blip"))
    working = FakeLLMProvider(reply="from second provider")
    registry = _registry(ollama=failing, openai=working)
    router = LLMRouter(registry, FallbackChainStrategy(["ollama", "openai"]))

    result = await router.generate([_message()])

    assert result == "from second provider"
    statuses = {s.info.name: s for s in registry.list_statuses()}
    assert statuses["ollama"].metrics.failed_requests == 1
    assert statuses["openai"].metrics.successful_requests == 1


@pytest.mark.parametrize(
    "error_cls",
    [ProviderAuthenticationError, ProviderInvalidRequestError, ProviderModelNotFoundError],
)
@pytest.mark.asyncio
async def test_non_retryable_errors_raise_immediately_without_trying_the_next_provider(
    error_cls: type,
) -> None:
    failing = FakeLLMProvider(fail_with=error_cls("bad"))
    never_called = FakeLLMProvider(reply="should not be reached")
    registry = _registry(ollama=failing, openai=never_called)
    router = LLMRouter(registry, FallbackChainStrategy(["ollama", "openai"]))

    with pytest.raises(error_cls):
        await router.generate([_message()])

    assert never_called.received_messages == []


@pytest.mark.asyncio
async def test_raises_no_available_provider_error_when_every_candidate_fails() -> None:
    registry = _registry(
        ollama=FakeLLMProvider(fail_with=RuntimeError("down")),
        openai=FakeLLMProvider(fail_with=RuntimeError("also down")),
    )
    router = LLMRouter(registry, FallbackChainStrategy(["ollama", "openai"]))

    with pytest.raises(NoAvailableProviderError):
        await router.generate([_message()])


@pytest.mark.asyncio
async def test_raises_no_available_provider_error_when_no_candidates_selected() -> None:
    registry = _registry(ollama=FakeLLMProvider())
    router = LLMRouter(registry, FallbackChainStrategy([]))  # empty chain -> no candidates

    with pytest.raises(NoAvailableProviderError):
        await router.generate([_message()])


@pytest.mark.asyncio
async def test_stream_yields_chunks_from_the_selected_provider() -> None:
    registry = _registry(ollama=FakeLLMProvider(reply="hello world"))
    router = LLMRouter(registry, PriorityOrderStrategy())

    chunks = [c async for c in router.stream_chat([_message()])]

    assert "".join(chunks) == "hello world "


@pytest.mark.asyncio
async def test_stream_falls_back_when_the_first_provider_fails_before_yielding() -> None:
    failing = FakeLLMProvider(fail_with=RuntimeError("never starts"))
    working = FakeLLMProvider(reply="second provider stream")
    registry = _registry(ollama=failing, openai=working)
    router = LLMRouter(registry, FallbackChainStrategy(["ollama", "openai"]))

    chunks = [c async for c in router.stream([_message()])]

    assert "".join(chunks) == "second provider stream "


@pytest.mark.asyncio
async def test_stream_does_not_fall_back_after_partial_content_was_already_yielded() -> None:
    class _PartialThenFailProvider:
        model_name = "partial"

        async def chat(self, messages):
            raise AssertionError("not used")

        async def stream_chat(self, messages):
            yield "partial "
            raise RuntimeError("dies mid-stream")

        async def health(self):
            raise AssertionError("not used")

    never_called = FakeLLMProvider(reply="should not be reached")
    registry = _registry(ollama=_PartialThenFailProvider(), openai=never_called)
    router = LLMRouter(registry, FallbackChainStrategy(["ollama", "openai"]))

    chunks = []
    with pytest.raises(RuntimeError, match="dies mid-stream"):
        async for chunk in router.stream([_message()]):
            chunks.append(chunk)

    assert chunks == ["partial "]
    assert never_called.received_messages == []


@pytest.mark.asyncio
async def test_health_reports_available_when_a_healthy_provider_exists() -> None:
    registry = _registry(ollama=FakeLLMProvider())
    router = LLMRouter(registry, PriorityOrderStrategy())

    health = await router.health()

    assert health.available is True


@pytest.mark.asyncio
async def test_health_reports_unavailable_when_no_providers_are_registered() -> None:
    router = LLMRouter(ProviderRegistry(), PriorityOrderStrategy())

    health = await router.health()

    assert health.available is False


def test_model_name_reflects_the_first_candidates_supported_model() -> None:
    registry = ProviderRegistry()
    registry.register(
        FakeLLMProvider(),
        ProviderInfo(
            name="ollama",
            provider_type=ProviderType.OLLAMA,
            supported_models=["llama3.2"],
            priority=0,
        ),
    )
    router = LLMRouter(registry, PriorityOrderStrategy())

    assert router.model_name == "llama3.2"


def test_model_name_falls_back_to_router_when_no_candidates() -> None:
    router = LLMRouter(ProviderRegistry(), PriorityOrderStrategy())

    assert router.model_name == "router"


@pytest.mark.asyncio
async def test_local_only_excludes_cloud_providers_from_candidates() -> None:
    registry = ProviderRegistry()
    registry.register(
        FakeLLMProvider(fail_with=RuntimeError("should not run")),
        _info("cloud-only", is_local=False),
    )
    router = LLMRouter(registry, PriorityOrderStrategy(), local_only=True)

    with pytest.raises(NoAvailableProviderError):
        await router.generate([_message()])


@pytest.mark.asyncio
async def test_explicit_provider_override_is_threaded_through_generate() -> None:
    ollama = FakeLLMProvider(reply="ollama reply")
    openai = FakeLLMProvider(reply="openai reply")
    registry = _registry(ollama=ollama, openai=openai)
    router = LLMRouter(registry, ExplicitProviderStrategy())

    result = await router.generate([_message()], provider="openai")

    assert result == "openai reply"
    assert ollama.received_messages == []
