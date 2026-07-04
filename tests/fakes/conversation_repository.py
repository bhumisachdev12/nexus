from datetime import UTC, datetime
from uuid import UUID

from nexus.core.entities.conversation import Conversation, Message


class FakeConversationRepository:
    """In-memory ConversationRepository for unit/e2e tests — no DB involved."""

    def __init__(self) -> None:
        self.conversations: dict[UUID, Conversation] = {}
        self.messages: dict[UUID, list[Message]] = {}

    async def create_conversation(self, conversation: Conversation) -> None:
        self.conversations[conversation.id] = conversation
        self.messages[conversation.id] = []

    async def get_conversation(self, conversation_id: UUID) -> Conversation | None:
        return self.conversations.get(conversation_id)

    async def list_conversations(
        self, *, limit: int | None = None, offset: int = 0
    ) -> list[Conversation]:
        ordered = sorted(self.conversations.values(), key=lambda c: c.updated_at, reverse=True)
        sliced = ordered[offset:]
        return sliced[:limit] if limit is not None else sliced

    async def add_message(self, message: Message) -> None:
        self.messages.setdefault(message.conversation_id, []).append(message)
        conversation = self.conversations.get(message.conversation_id)
        if conversation is not None:
            now = datetime.now(UTC)
            conversation.updated_at = now
            conversation.last_message_at = now
            conversation.message_count += 1

    async def get_messages(
        self, conversation_id: UUID, *, limit: int | None = None, offset: int = 0
    ) -> list[Message]:
        all_messages = self.messages.get(conversation_id, [])
        sliced = all_messages[offset:]
        return list(sliced[:limit] if limit is not None else sliced)
