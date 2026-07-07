import pytest

from nexus.application.chat.conversation_context import ConversationContextService
from nexus.application.chat.dto import SendMessageInput
from nexus.application.chat.send_message import SendMessageUseCase
from nexus.application.chat.stream_message import StreamMessageUseCase
from nexus.application.llm.provider_registry import ProviderRegistry
from nexus.application.llm.router import LLMRouter
from nexus.application.llm.routing.strategies import FallbackChainStrategy
from nexus.core.entities.provider import ProviderInfo, ProviderType
from tests.fakes.conversation_repository import FakeConversationRepository
from tests.fakes.llm_provider import FakeLLMProvider


def _router(primary: FakeLLMProvider, backup: FakeLLMProvider | None = None) -> LLMRouter:
    registry = ProviderRegistry()
    registry.register(
        primary, ProviderInfo(name="primary", provider_type=ProviderType.OLLAMA, priority=1)
    )
    chain = ["primary"]
    if backup is not None:
        registry.register(
            backup, ProviderInfo(name="backup", provider_type=ProviderType.OPENAI, priority=2)
        )
        chain.append("backup")
    return LLMRouter(registry, FallbackChainStrategy(chain))


@pytest.mark.asyncio
async def test_send_message_use_case_works_unmodified_with_a_router_in_place_of_a_provider() -> (
    None
):
    """Requirement 9's central claim: `SendMessageUseCase` (Phase 1 code,
    untouched by Phase 9) only ever depends on the `LLMProvider` Protocol —
    handing it an `LLMRouter` instead of a raw provider requires zero
    changes to this use case.
    """
    router = _router(FakeLLMProvider(reply="routed reply"))
    repo = FakeConversationRepository()
    use_case = SendMessageUseCase(ConversationContextService(repo), router)

    result = await use_case.execute(SendMessageInput(conversation_id=None, content="hello"))

    assert result.message.content == "routed reply"


@pytest.mark.asyncio
async def test_send_message_use_case_transparently_benefits_from_router_fallback() -> None:
    """The chat use case has no idea a fallback happened — it just gets a reply."""
    failing_primary = FakeLLMProvider(fail_with=RuntimeError("primary is down"))
    backup = FakeLLMProvider(reply="backup saved the day")
    router = _router(failing_primary, backup)
    repo = FakeConversationRepository()
    use_case = SendMessageUseCase(ConversationContextService(repo), router)

    result = await use_case.execute(SendMessageInput(conversation_id=None, content="hello"))

    assert result.message.content == "backup saved the day"


@pytest.mark.asyncio
async def test_stream_message_use_case_streams_through_the_router_unmodified() -> None:
    router = _router(FakeLLMProvider(reply="stream me"))
    repo = FakeConversationRepository()
    use_case = StreamMessageUseCase(ConversationContextService(repo), router)

    prepared = await use_case.prepare(SendMessageInput(conversation_id=None, content="hi"))
    chunks = [chunk async for chunk in use_case.execute(prepared)]

    full_text = "".join(c.delta for c in chunks)
    assert full_text == "stream me "
    assert chunks[-1].done is True


@pytest.mark.asyncio
async def test_conversation_is_stamped_with_the_routers_model_name() -> None:
    router = _router(
        FakeLLMProvider(reply="hi"),
    )
    repo = FakeConversationRepository()
    use_case = SendMessageUseCase(ConversationContextService(repo), router)

    result = await use_case.execute(SendMessageInput(conversation_id=None, content="hello"))

    conversation = await repo.get_conversation(result.conversation_id)
    assert conversation.model_name == router.model_name
