from dataclasses import dataclass
from uuid import UUID

from nexus.core.entities.conversation import Message


@dataclass
class SendMessageInput:
    content: str
    conversation_id: UUID | None = None


@dataclass
class SendMessageResult:
    conversation_id: UUID
    message: Message


@dataclass
class StreamChunk:
    conversation_id: UUID
    delta: str
    done: bool
