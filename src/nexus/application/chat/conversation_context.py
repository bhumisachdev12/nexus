from datetime import UTC, datetime
from uuid import UUID, uuid4

from nexus.application.chat.title import generate_title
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

    async def get_or_create(
        self,
        conversation_id: UUID | None,
        *,
        first_message_content: str | None = None,
        model_name: str | None = None,
    ) -> Conversation:
        if conversation_id is None:
            return await self._create_conversation(first_message_content, model_name)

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

    async def _create_conversation(
        self, first_message_content: str | None, model_name: str | None
    ) -> Conversation:
        now = datetime.now(UTC)
        title = generate_title(first_message_content) if first_message_content else None
        conversation = Conversation(
            id=uuid4(),
            title=title,
            created_at=now,
            updated_at=now,
            model_name=model_name,
        )
        await self._repo.create_conversation(conversation)
        return conversation
