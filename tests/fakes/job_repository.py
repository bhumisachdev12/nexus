from uuid import UUID

from nexus.core.entities.job import Job, JobStatus
from nexus.core.exceptions import JobNotFoundError


class FakeJobRepository:
    """In-memory JobRepository for unit tests — no DB involved."""

    def __init__(self) -> None:
        self.jobs: dict[UUID, Job] = {}

    async def create(self, job: Job) -> None:
        self.jobs[job.id] = job

    async def get(self, job_id: UUID) -> Job | None:
        return self.jobs.get(job_id)

    async def update(self, job: Job) -> None:
        if job.id not in self.jobs:
            raise JobNotFoundError(job.id)
        self.jobs[job.id] = job

    async def list(
        self,
        *,
        status: JobStatus | None = None,
        job_type: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[Job]:
        jobs = sorted(self.jobs.values(), key=lambda j: j.created_at, reverse=True)
        if status is not None:
            jobs = [j for j in jobs if j.status == status]
        if job_type is not None:
            jobs = [j for j in jobs if j.type == job_type]
        sliced = jobs[offset:]
        return sliced[:limit] if limit is not None else sliced

    async def delete(self, job_id: UUID) -> None:
        if job_id not in self.jobs:
            raise JobNotFoundError(job_id)
        del self.jobs[job_id]
