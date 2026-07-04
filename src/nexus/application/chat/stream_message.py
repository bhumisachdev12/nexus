from collections.abc import AsyncIterator
from dataclasses import dataclass
from uuid import UUID

from nexus.application.chat.conversation_context import ConversationContextService
from nexus.application.chat.dto import SendMessageInput, StreamChunk
from nexus.core.entities.conversation import Message, Role
from nexus.core.ports.llm_provider import LLMProvider


@dataclass
class PreparedStream:
    conversation_id: UUID
    messages: list[Message]


class StreamMessageUseCase:
    """Send one message and stream back the assistant reply chunk by chunk.

    Split into `prepare()` and `execute()` on purpose: once an HTTP response
    starts streaming, its status code is locked in — a mid-stream error
    can no longer become a 404/503. `prepare()` does everything that can
    fail with a clean HTTP status (e.g. an unknown conversation_id) *before*
    the caller opens the stream; `execute()` only does the part that can't
    be validated up front (the actual LLM call).
    """

    def __init__(self, context: ConversationContextService, llm_provider: LLMProvider) -> None:
        self._context = context
        self._llm_provider = llm_provider

    async def prepare(self, input_data: SendMessageInput) -> PreparedStream:
        conversation = await self._context.get_or_create(
            input_data.conversation_id,
            first_message_content=input_data.content,
            model_name=self._llm_provider.model_name,
        )
        history = await self._context.load_history(conversation.id)

        user_message = await self._context.append_message(
            conversation.id, Role.USER, input_data.content
        )

        return PreparedStream(conversation_id=conversation.id, messages=[*history, user_message])

    async def execute(self, prepared: PreparedStream) -> AsyncIterator[StreamChunk]:
        full_reply = ""
        async for delta in self._llm_provider.stream_chat(prepared.messages):
            full_reply += delta
            yield StreamChunk(conversation_id=prepared.conversation_id, delta=delta, done=False)

        await self._context.append_message(prepared.conversation_id, Role.ASSISTANT, full_reply)
        yield StreamChunk(conversation_id=prepared.conversation_id, delta="", done=True)
