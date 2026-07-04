from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from nexus.core.entities.conversation import Conversation, Message
from nexus.infrastructure.persistence.mappers import (
    conversation_to_entity,
    conversation_to_model,
    message_to_entity,
    message_to_model,
)
from nexus.infrastructure.persistence.models import ConversationModel, MessageModel


class SQLAlchemyConversationRepository:
    """ConversationRepository implementation backed by SQLAlchemy.

    Implements `core.ports.conversation_repository.ConversationRepository`
    structurally — no SQLAlchemy type ever crosses into `application/`.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_conversation(self, conversation: Conversation) -> None:
        self._session.add(conversation_to_model(conversation))
        await self._session.commit()

    async def get_conversation(self, conversation_id: UUID) -> Conversation | None:
        model = await self._session.get(ConversationModel, str(conversation_id))
        return conversation_to_entity(model) if model else None

    async def list_conversations(
        self, *, limit: int | None = None, offset: int = 0
    ) -> list[Conversation]:
        stmt = select(ConversationModel).order_by(ConversationModel.updated_at.desc())
        stmt = stmt.offset(offset)
        if limit is not None:
            stmt = stmt.limit(limit)

        result = await self._session.execute(stmt)
        return [conversation_to_entity(model) for model in result.scalars().all()]

    async def add_message(self, message: Message) -> None:
        self._session.add(message_to_model(message))
        await self._touch_conversation(message.conversation_id)
        await self._session.commit()

    async def get_messages(
        self, conversation_id: UUID, *, limit: int | None = None, offset: int = 0
    ) -> list[Message]:
        stmt = (
            select(MessageModel)
            .where(MessageModel.conversation_id == str(conversation_id))
            .order_by(MessageModel.created_at)
            .offset(offset)
        )
        if limit is not None:
            stmt = stmt.limit(limit)

        result = await self._session.execute(stmt)
        return [message_to_entity(model) for model in result.scalars().all()]

    async def _touch_conversation(self, conversation_id: UUID) -> None:
        conversation_model = await self._session.get(ConversationModel, str(conversation_id))
        if conversation_model is not None:
            now = datetime.now(UTC).isoformat()
            conversation_model.updated_at = now
            conversation_model.last_message_at = now
            conversation_model.message_count += 1
