from uuid import uuid4

import pytest

from nexus.application.chat.conversation_context import ConversationContextService
from nexus.application.chat.dto import SendMessageInput
from nexus.application.chat.stream_message import StreamMessageUseCase
from nexus.core.entities.conversation import Role
from nexus.core.exceptions import ConversationNotFoundError
from tests.fakes.conversation_repository import FakeConversationRepository
from tests.fakes.llm_provider import FakeLLMProvider


@pytest.mark.asyncio
async def test_streams_chunks_and_persists_full_reply() -> None:
    repo = FakeConversationRepository()
    llm = FakeLLMProvider(reply="hello world")
    use_case = StreamMessageUseCase(ConversationContextService(repo), llm)

    prepared = await use_case.prepare(SendMessageInput(content="hi"))
    chunks = [chunk async for chunk in use_case.execute(prepared)]

    assert [c.delta for c in chunks[:-1]] == ["hello ", "world "]
    assert chunks[-1].done is True
    assert chunks[-1].delta == ""
    assert all(c.conversation_id == prepared.conversation_id for c in chunks)

    stored = await repo.get_messages(prepared.conversation_id)
    assert [m.role for m in stored] == [Role.USER, Role.ASSISTANT]
    assert stored[1].content == "hello world "

    conversation = await repo.get_conversation(prepared.conversation_id)
    assert conversation.title == "hi"
    assert conversation.model_name == "fake-model"
    assert conversation.message_count == 2


@pytest.mark.asyncio
async def test_prepare_raises_when_conversation_id_unknown() -> None:
    repo = FakeConversationRepository()
    use_case = StreamMessageUseCase(ConversationContextService(repo), FakeLLMProvider())

    with pytest.raises(ConversationNotFoundError):
        await use_case.prepare(SendMessageInput(content="hi", conversation_id=uuid4()))
