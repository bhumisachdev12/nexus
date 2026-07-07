from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class JobOut(BaseModel):
    id: UUID
    type: str
    status: str
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    retry_count: int
    max_retries: int
    payload: dict[str, Any]
    result: dict[str, Any] | None
    error: str | None
