from datetime import UTC, datetime
from uuid import UUID, uuid4

from nexus.core.entities.conversation import Conversation, Message, Role
from nexus.core.exceptions import ConversationNotFoundError
from nexus.core.ports.conversation_repository import ConversationRepository


class ConversationContextService:
    """Shared conversation bookkeeping used by every chat use case.

    Factored out so `SendMessageUseCase` and `StreamMessageUseCase` compose
    over the same logic instead of each re-implementing "find or create a
    conversation" / "load history" / "append a message" — composition over
    inheritance, per project convention.
    """

    def __init__(self, conversation_repo: ConversationRepository) -> None:
        self._repo = conversation_repo

    async def get_or_create(self, conversation_id: UUID | None) -> Conversation:
        if conversation_id is None:
            return await self._create_conversation()

        conversation = await self._repo.get_conversation(conversation_id)
        if conversation is None:
            raise ConversationNotFoundError(conversation_id)
        return conversation

    async def load_history(self, conversation_id: UUID) -> list[Message]:
        return await self._repo.get_messages(conversation_id)

    async def append_message(self, conversation_id: UUID, role: Role, content: str) -> Message:
        message = Message(
            id=uuid4(),
            conversation_id=conversation_id,
            role=role,
            content=content,
            created_at=datetime.now(UTC),
        )
        await self._repo.add_message(message)
        return message

    async def _create_conversation(self) -> Conversation:
        now = datetime.now(UTC)
        conversation = Conversation(id=uuid4(), title=None, created_at=now, updated_at=now)
        await self._repo.create_conversation(conversation)
        return conversation
