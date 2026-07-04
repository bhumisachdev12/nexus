from typing import Protocol
from uuid import UUID

from nexus.core.entities.conversation import Conversation, Message


class ConversationRepository(Protocol):
    """Persistence boundary for conversations and their messages.

    Concrete storage (SQLite today, Postgres later) lives entirely behind
    this Protocol in `infrastructure/persistence` — the application layer
    never sees SQLAlchemy.

    `list_conversations`/`get_messages` take `limit`/`offset` even though no
    caller paginates yet — added now so listing a large history later
    doesn't require another interface change, just callers passing real
    values.
    """

    async def create_conversation(self, conversation: Conversation) -> None: ...

    async def get_conversation(self, conversation_id: UUID) -> Conversation | None: ...

    async def list_conversations(
        self, *, limit: int | None = None, offset: int = 0
    ) -> list[Conversation]:
        """Return conversations ordered most-recently-updated first."""
        ...

    async def add_message(self, message: Message) -> None: ...

    async def get_messages(
        self, conversation_id: UUID, *, limit: int | None = None, offset: int = 0
    ) -> list[Message]:
        """Return messages for a conversation in chronological order."""
        ...
