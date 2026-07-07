import asyncio
from uuid import uuid4

import pytest

from nexus.application.jobs.handler_registry import JobHandlerRegistry
from nexus.application.jobs.runner import BackgroundJobRunner
from nexus.application.jobs.worker_pool import JobWorkerPool
from nexus.core.entities.job import Job, JobStatus
from nexus.infrastructure.jobs.queue import InMemoryJobQueue
from tests.fakes.job_repository import FakeJobRepository


def _job() -> Job:
    return Job(id=uuid4(), type="test")


@pytest.mark.asyncio
async def test_worker_pool_executes_enqueued_jobs() -> None:
    handlers = JobHandlerRegistry()

    async def handler(payload):
        return {"ok": True}

    handlers.register("test", handler)
    repo = FakeJobRepository()
    queue = InMemoryJobQueue()
    runner = BackgroundJobRunner(repo, handlers)
    pool = JobWorkerPool(queue, runner, worker_count=2)

    await pool.start()
    job = _job()
    await repo.create(job)
    await queue.enqueue(job)

    for _ in range(50):
        if repo.jobs[job.id].status == JobStatus.COMPLETED:
            break
        await asyncio.sleep(0.02)

    assert repo.jobs[job.id].status == JobStatus.COMPLETED
    await pool.shutdown()


@pytest.mark.asyncio
async def test_multiple_workers_process_jobs_concurrently() -> None:
    handlers = JobHandlerRegistry()

    async def slow_handler(payload):
        await asyncio.sleep(0.1)
        return {"ok": True}

    handlers.register("test", slow_handler)
    repo = FakeJobRepository()
    queue = InMemoryJobQueue()
    runner = BackgroundJobRunner(repo, handlers)
    pool = JobWorkerPool(queue, runner, worker_count=3)

    await pool.start()
    jobs = [_job() for _ in range(3)]
    for job in jobs:
        await repo.create(job)
        await queue.enqueue(job)

    start = asyncio.get_event_loop().time()
    for _ in range(50):
        if all(repo.jobs[j.id].status == JobStatus.COMPLETED for j in jobs):
            break
        await asyncio.sleep(0.02)
    elapsed = asyncio.get_event_loop().time() - start

    assert all(repo.jobs[j.id].status == JobStatus.COMPLETED for j in jobs)
    # 3 workers running 0.1s jobs concurrently should finish well under 3x0.1s serial time
    assert elapsed < 0.3
    await pool.shutdown()


@pytest.mark.asyncio
async def test_start_is_idempotent() -> None:
    queue = InMemoryJobQueue()
    runner = BackgroundJobRunner(FakeJobRepository(), JobHandlerRegistry())
    pool = JobWorkerPool(queue, runner, worker_count=2)

    await pool.start()
    workers_after_first_start = list(pool._workers)
    await pool.start()

    assert pool._workers == workers_after_first_start
    await pool.shutdown()


@pytest.mark.asyncio
async def test_graceful_shutdown_stops_all_workers() -> None:
    queue = InMemoryJobQueue()
    runner = BackgroundJobRunner(FakeJobRepository(), JobHandlerRegistry())
    pool = JobWorkerPool(queue, runner, worker_count=3)

    await pool.start()
    assert pool.is_running is True

    await pool.shutdown()

    assert pool.is_running is False


@pytest.mark.asyncio
async def test_shutdown_before_start_is_a_no_op() -> None:
    queue = InMemoryJobQueue()
    runner = BackgroundJobRunner(FakeJobRepository(), JobHandlerRegistry())
    pool = JobWorkerPool(queue, runner, worker_count=2)

    await pool.shutdown()  # should not raise

    assert pool.is_running is False
