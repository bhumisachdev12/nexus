from uuid import uuid4

import pytest

from nexus.application.jobs.handler_registry import JobHandlerRegistry
from nexus.application.jobs.runner import BackgroundJobRunner
from nexus.core.entities.job import Job, JobStatus
from nexus.core.exceptions import (
    JobCancelledError,
    JobNotFoundError,
    JobPermissionError,
    JobValidationError,
)
from tests.fakes.job_repository import FakeJobRepository


def _job(job_type: str = "test", **overrides) -> Job:
    defaults = {"id": uuid4(), "type": job_type}
    defaults.update(overrides)
    return Job(**defaults)


def _runner(
    handlers: JobHandlerRegistry, **kwargs
) -> tuple[BackgroundJobRunner, FakeJobRepository]:
    repo = FakeJobRepository()
    return BackgroundJobRunner(repo, handlers, **kwargs), repo


@pytest.mark.asyncio
async def test_successful_job_completes_and_records_result() -> None:
    handlers = JobHandlerRegistry()

    async def handler(payload):
        return {"doubled": payload["n"] * 2}

    handlers.register("test", handler)
    runner, repo = _runner(handlers)
    job = _job(payload={"n": 21})
    await repo.create(job)

    result = await runner.run(job)

    assert result.status == JobStatus.COMPLETED
    assert result.result == {"doubled": 42}
    assert result.started_at is not None
    assert result.completed_at is not None
    assert repo.jobs[job.id].status == JobStatus.COMPLETED


@pytest.mark.asyncio
async def test_unknown_job_type_fails_without_retry() -> None:
    runner, repo = _runner(JobHandlerRegistry())
    job = _job(job_type="nonexistent", max_retries=5)
    await repo.create(job)

    result = await runner.run(job)

    assert result.status == JobStatus.FAILED
    assert "nonexistent" in result.error
    assert result.retry_count == 0


@pytest.mark.asyncio
async def test_validation_error_fails_without_retry() -> None:
    handlers = JobHandlerRegistry()

    async def handler(payload):
        raise JobValidationError("bad payload")

    handlers.register("test", handler)
    runner, repo = _runner(handlers)
    job = _job(max_retries=5)
    await repo.create(job)

    result = await runner.run(job)

    assert result.status == JobStatus.FAILED
    assert result.error == "bad payload"
    assert result.retry_count == 0


@pytest.mark.asyncio
async def test_permission_error_fails_without_retry() -> None:
    handlers = JobHandlerRegistry()

    async def handler(payload):
        raise JobPermissionError("not allowed")

    handlers.register("test", handler)
    runner, repo = _runner(handlers)
    job = _job(max_retries=5)
    await repo.create(job)

    result = await runner.run(job)

    assert result.status == JobStatus.FAILED
    assert result.retry_count == 0


@pytest.mark.asyncio
async def test_cancelled_error_marks_job_cancelled_not_failed() -> None:
    handlers = JobHandlerRegistry()

    async def handler(payload):
        raise JobCancelledError("cancelled mid-flight")

    handlers.register("test", handler)
    runner, repo = _runner(handlers)
    job = _job()
    await repo.create(job)

    result = await runner.run(job)

    assert result.status == JobStatus.CANCELLED


@pytest.mark.asyncio
async def test_transient_failure_is_retried_until_success() -> None:
    handlers = JobHandlerRegistry()
    calls = {"count": 0}

    async def handler(payload):
        calls["count"] += 1
        if calls["count"] <= 2:
            raise RuntimeError("transient")
        return {"ok": True}

    handlers.register("test", handler)
    runner, repo = _runner(handlers, retry_backoff_seconds=0.0)
    job = _job(max_retries=3)
    await repo.create(job)

    result = await runner.run(job)

    assert result.status == JobStatus.COMPLETED
    assert calls["count"] == 3
    assert result.retry_count == 2


@pytest.mark.asyncio
async def test_exhausting_retries_marks_job_failed() -> None:
    handlers = JobHandlerRegistry()

    async def handler(payload):
        raise RuntimeError("always fails")

    handlers.register("test", handler)
    runner, repo = _runner(handlers, retry_backoff_seconds=0.0)
    job = _job(max_retries=2)
    await repo.create(job)

    result = await runner.run(job)

    assert result.status == JobStatus.FAILED
    assert result.retry_count == 2
    assert "always fails" in result.error


@pytest.mark.asyncio
async def test_job_max_retries_overrides_runner_default() -> None:
    handlers = JobHandlerRegistry()
    calls = {"count": 0}

    async def handler(payload):
        calls["count"] += 1
        raise RuntimeError("fails")

    handlers.register("test", handler)
    runner, repo = _runner(handlers, default_max_retries=0, retry_backoff_seconds=0.0)
    job = _job(max_retries=2)
    await repo.create(job)

    await runner.run(job)

    assert calls["count"] == 3  # initial attempt + 2 retries, not the runner's default of 0


@pytest.mark.asyncio
async def test_already_cancelled_job_is_skipped_without_executing() -> None:
    handlers = JobHandlerRegistry()
    calls = {"count": 0}

    async def handler(payload):
        calls["count"] += 1
        return {"ok": True}

    handlers.register("test", handler)
    runner, repo = _runner(handlers)
    job = _job(status=JobStatus.CANCELLED)
    await repo.create(job)

    result = await runner.run(job)

    assert result.status == JobStatus.CANCELLED
    assert calls["count"] == 0


@pytest.mark.asyncio
async def test_cancel_pending_job() -> None:
    runner, repo = _runner(JobHandlerRegistry())
    job = _job()
    await repo.create(job)

    result = await runner.cancel(job.id)

    assert result.status == JobStatus.CANCELLED
    assert result.completed_at is not None


@pytest.mark.asyncio
async def test_cancel_unknown_job_raises_not_found() -> None:
    runner, _repo = _runner(JobHandlerRegistry())

    with pytest.raises(JobNotFoundError):
        await runner.cancel(uuid4())


@pytest.mark.asyncio
async def test_cancel_already_running_job_raises() -> None:
    runner, repo = _runner(JobHandlerRegistry())
    job = _job(status=JobStatus.RUNNING)
    await repo.create(job)

    with pytest.raises(JobCancelledError):
        await runner.cancel(job.id)
