from uuid import UUID

from pydantic import BaseModel, Field


class RunAgentRequest(BaseModel):
    objective: str = Field(min_length=1)


class RunAgentResponse(BaseModel):
    job_id: UUID
