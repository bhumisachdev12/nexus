from datetime import datetime
from uuid import UUID

from nexus.core.entities.conversation import Conversation, Message, Role
from nexus.infrastructure.persistence.models import ConversationModel, MessageModel


def conversation_to_model(conversation: Conversation) -> ConversationModel:
    return ConversationModel(
        id=str(conversation.id),
        title=conversation.title,
        created_at=conversation.created_at.isoformat(),
        updated_at=conversation.updated_at.isoformat(),
        last_message_at=(
            conversation.last_message_at.isoformat() if conversation.last_message_at else None
        ),
        model_name=conversation.model_name,
        message_count=conversation.message_count,
    )


def conversation_to_entity(model: ConversationModel) -> Conversation:
    return Conversation(
        id=UUID(model.id),
        title=model.title,
        created_at=datetime.fromisoformat(model.created_at),
        updated_at=datetime.fromisoformat(model.updated_at),
        last_message_at=(
            datetime.fromisoformat(model.last_message_at) if model.last_message_at else None
        ),
        model_name=model.model_name,
        message_count=model.message_count,
    )


def message_to_model(message: Message) -> MessageModel:
    return MessageModel(
        id=str(message.id),
        conversation_id=str(message.conversation_id),
        role=message.role.value,
        content=message.content,
        created_at=message.created_at.isoformat(),
    )


def message_to_entity(model: MessageModel) -> Message:
    return Message(
        id=UUID(model.id),
        conversation_id=UUID(model.conversation_id),
        role=Role(model.role),
        content=model.content,
        created_at=datetime.fromisoformat(model.created_at),
    )
