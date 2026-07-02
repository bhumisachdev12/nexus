from uuid import UUID

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    conversation_id: UUID | None = None
    stream: bool = False


class MessageResponse(BaseModel):
    role: str
    content: str


class ChatResponse(BaseModel):
    conversation_id: UUID
    message: MessageResponse
