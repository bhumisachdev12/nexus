from uuid import uuid4

import pytest

from nexus.application.chat.conversation_context import ConversationContextService
from nexus.application.chat.dto import SendMessageInput
from nexus.application.chat.send_message import SendMessageUseCase
from nexus.core.entities.conversation import Role
from nexus.core.exceptions import ConversationNotFoundError
from tests.fakes.conversation_repository import FakeConversationRepository
from tests.fakes.llm_provider import FakeLLMProvider


def _make_use_case(
    reply: str = "hello there",
) -> tuple[SendMessageUseCase, FakeConversationRepository, FakeLLMProvider]:
    repo = FakeConversationRepository()
    llm = FakeLLMProvider(reply=reply)
    use_case = SendMessageUseCase(ConversationContextService(repo), llm)
    return use_case, repo, llm


@pytest.mark.asyncio
async def test_creates_new_conversation_when_none_given() -> None:
    use_case, repo, _llm = _make_use_case(reply="hi!")

    result = await use_case.execute(SendMessageInput(content="hello"))

    assert result.conversation_id in repo.conversations
    assert result.message.role == Role.ASSISTANT
    assert result.message.content == "hi!"

    stored = await repo.get_messages(result.conversation_id)
    assert [m.role for m in stored] == [Role.USER, Role.ASSISTANT]
    assert stored[0].content == "hello"

    conversation = await repo.get_conversation(result.conversation_id)
    assert conversation.title == "hello"
    assert conversation.model_name == "fake-model"
    assert conversation.message_count == 2
    assert conversation.last_message_at is not None


@pytest.mark.asyncio
async def test_reuses_existing_conversation_and_loads_history() -> None:
    use_case, repo, llm = _make_use_case(reply="ack")

    first = await use_case.execute(SendMessageInput(content="first message"))
    await use_case.execute(
        SendMessageInput(content="second message", conversation_id=first.conversation_id)
    )

    all_messages = await repo.get_messages(first.conversation_id)
    assert [m.content for m in all_messages] == [
        "first message",
        "ack",
        "second message",
        "ack",
    ]

    # the second LLM call should see the full prior history plus the new message
    second_call_contents = [m.content for m in llm.received_messages[1]]
    assert second_call_contents == ["first message", "ack", "second message"]


@pytest.mark.asyncio
async def test_raises_when_conversation_id_unknown() -> None:
    use_case, _repo, _llm = _make_use_case()

    with pytest.raises(ConversationNotFoundError):
        await use_case.execute(SendMessageInput(content="hi", conversation_id=uuid4()))
