from typing import Protocol
from uuid import UUID

from nexus.core.entities.job import Job, JobStatus


class JobRepository(Protocol):
    """Persistence boundary for jobs — no infrastructure knowledge.

    Mirrors `ConversationRepository`'s shape (Phase 1): concrete storage
    lives entirely behind this Protocol in `infrastructure/persistence`.
    """

    async def create(self, job: Job) -> None: ...

    async def get(self, job_id: UUID) -> Job | None: ...

    async def update(self, job: Job) -> None: ...

    async def list(
        self,
        *,
        status: JobStatus | None = None,
        job_type: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[Job]: ...

    async def delete(self, job_id: UUID) -> None: ...
