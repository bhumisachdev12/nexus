from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class Role(StrEnum):
    """Who authored a message, in the vocabulary the LLM provider expects."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


@dataclass
class Message:
    id: UUID
    conversation_id: UUID
    role: Role
    content: str
    created_at: datetime


@dataclass
class Conversation:
    id: UUID
    title: str | None
    created_at: datetime
    updated_at: datetime
    last_message_at: datetime | None = None
    model_name: str | None = None
    message_count: int = 0
