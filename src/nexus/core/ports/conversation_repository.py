from typing import Protocol
from uuid import UUID

from nexus.core.entities.conversation import Conversation, Message


class ConversationRepository(Protocol):
    """Persistence boundary for conversations and their messages.

    Concrete storage (SQLite today, Postgres later) lives entirely behind
    this Protocol in `infrastructure/persistence` — the application layer
    never sees SQLAlchemy.
    """

    async def create_conversation(self, conversation: Conversation) -> None: ...

    async def get_conversation(self, conversation_id: UUID) -> Conversation | None: ...

    async def add_message(self, message: Message) -> None: ...

    async def get_messages(self, conversation_id: UUID) -> list[Message]:
        """Return messages for a conversation in chronological order."""
        ...
