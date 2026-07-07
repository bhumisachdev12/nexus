from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class MemoryRecordOut(BaseModel):
    id: str
    memory_type: str
    content: str
    source: str
    created_at: datetime
    importance_score: float
    tags: list[str]
    conversation_id: UUID | None
    metadata: dict[str, Any]
