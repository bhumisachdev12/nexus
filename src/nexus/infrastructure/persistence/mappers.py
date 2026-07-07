import json
from datetime import datetime
from uuid import UUID

from nexus.core.entities.conversation import Conversation, Message, Role
from nexus.core.entities.job import Job, JobStatus
from nexus.infrastructure.persistence.models import ConversationModel, JobModel, MessageModel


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


def job_to_model(job: Job) -> JobModel:
    return JobModel(
        id=str(job.id),
        type=job.type,
        status=job.status.value,
        created_at=job.created_at.isoformat(),
        started_at=job.started_at.isoformat() if job.started_at else None,
        completed_at=job.completed_at.isoformat() if job.completed_at else None,
        scheduled_at=job.scheduled_at.isoformat() if job.scheduled_at else None,
        retry_count=job.retry_count,
        max_retries=job.max_retries,
        payload_json=json.dumps(job.payload),
        result_json=json.dumps(job.result) if job.result is not None else None,
        error=job.error,
    )


def job_to_entity(model: JobModel) -> Job:
    return Job(
        id=UUID(model.id),
        type=model.type,
        status=JobStatus(model.status),
        created_at=datetime.fromisoformat(model.created_at),
        started_at=datetime.fromisoformat(model.started_at) if model.started_at else None,
        completed_at=datetime.fromisoformat(model.completed_at) if model.completed_at else None,
        scheduled_at=datetime.fromisoformat(model.scheduled_at) if model.scheduled_at else None,
        retry_count=model.retry_count,
        max_retries=model.max_retries,
        payload=json.loads(model.payload_json),
        result=json.loads(model.result_json) if model.result_json is not None else None,
        error=model.error,
    )
