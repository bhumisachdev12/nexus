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

    async def add_message(self, message: Message) -> None:
        self.messages.setdefault(message.conversation_id, []).append(message)

    async def get_messages(self, conversation_id: UUID) -> list[Message]:
        return list(self.messages.get(conversation_id, []))
