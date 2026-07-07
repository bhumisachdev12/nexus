import asyncio
from datetime import UTC, datetime
from uuid import UUID

from nexus.application.jobs.handler_registry import JobHandlerRegistry
from nexus.core.entities.job import Job, JobStatus
from nexus.core.exceptions import (
    JobCancelledError,
    JobHandlerNotFoundError,
    JobNotFoundError,
    JobPermissionError,
    JobValidationError,
)
from nexus.core.ports.job_repository import JobRepository

_NON_RETRYABLE = (JobValidationError, JobPermissionError, JobCancelledError)


class BackgroundJobRunner:
    """Executes one `Job` to completion (including retries), persisting status along the way.

    Knows nothing about FastAPI, the queue, or how many workers exist —
    `JobWorkerPool` is what feeds it jobs. Retry policy mirrors
    `ToolExecutor`'s (Phase 3): validation/permission/cancellation are
    never retried, anything else is treated as transient up to the job's
    `max_retries` (falling back to a runner-wide default).
    """

    def __init__(
        self,
        job_repository: JobRepository,
        handler_registry: JobHandlerRegistry,
        *,
        default_max_retries: int = 0,
        retry_backoff_seconds: float = 0.1,
    ) -> None:
        self._repository = job_repository
        self._handlers = handler_registry
        self._default_max_retries = default_max_retries
        self._retry_backoff_seconds = retry_backoff_seconds

    async def run(self, job: Job) -> Job:
        current = await self._repository.get(job.id)
        if current is not None and current.status == JobStatus.CANCELLED:
            return current

        job.status = JobStatus.RUNNING
        job.started_at = datetime.now(UTC)
        await self._repository.update(job)

        try:
            handler = self._handlers.get(job.type)
        except JobHandlerNotFoundError as exc:
            return await self._fail(job, str(exc))

        max_retries = job.max_retries or self._default_max_retries
        while True:
            try:
                result = await handler(job.payload)
            except JobCancelledError:
                return await self._cancel(job)
            except _NON_RETRYABLE as exc:
                return await self._fail(job, str(exc))
            except Exception as exc:  # last-resort safety net: transient, gets retried
                if job.retry_count >= max_retries:
                    return await self._fail(job, str(exc))
                job.retry_count += 1
                await self._repository.update(job)
                if self._retry_backoff_seconds:
                    await asyncio.sleep(self._retry_backoff_seconds)
                continue
            else:
                return await self._complete(job, result)

    async def cancel(self, job_id: UUID) -> Job:
        """Cancel a job that hasn't started yet. Running/terminal jobs can't be cancelled
        this way — interrupting in-flight work is out of scope for this phase."""
        job = await self._repository.get(job_id)
        if job is None:
            raise JobNotFoundError(job_id)
        if job.status != JobStatus.PENDING:
            raise JobCancelledError(f"Cannot cancel job {job_id} in status {job.status.value}")
        return await self._cancel(job)

    async def _complete(self, job: Job, result: dict) -> Job:
        job.status = JobStatus.COMPLETED
        job.result = result
        job.completed_at = datetime.now(UTC)
        await self._repository.update(job)
        return job

    async def _fail(self, job: Job, error: str) -> Job:
        job.status = JobStatus.FAILED
        job.error = error
        job.completed_at = datetime.now(UTC)
        await self._repository.update(job)
        return job

    async def _cancel(self, job: Job) -> Job:
        job.status = JobStatus.CANCELLED
        job.completed_at = datetime.now(UTC)
        await self._repository.update(job)
        return job
