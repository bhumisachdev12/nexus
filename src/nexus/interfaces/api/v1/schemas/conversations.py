from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class ConversationSummary(BaseModel):
    id: UUID
    title: str | None
    model_name: str | None
    created_at: datetime
    updated_at: datetime
    last_message_at: datetime | None
    message_count: int


class MessageOut(BaseModel):
    id: UUID
    role: str
    content: str
    created_at: datetime
