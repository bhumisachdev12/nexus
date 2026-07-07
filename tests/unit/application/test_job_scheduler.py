import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from nexus.application.jobs.scheduler import JobScheduler
from nexus.core.entities.job import Job
from nexus.infrastructure.jobs.queue import InMemoryJobQueue
from tests.fakes.job_repository import FakeJobRepository


def _job() -> Job:
    return Job(id=uuid4(), type="test")


@pytest.mark.asyncio
async def test_run_now_enqueues_and_persists_immediately() -> None:
    queue = InMemoryJobQueue()
    repo = FakeJobRepository()
    scheduler = JobScheduler(queue, repo)
    job = _job()

    await scheduler.run_now(job)

    assert repo.jobs[job.id] is job
    assert queue.qsize() == 1


@pytest.mark.asyncio
async def test_schedule_delay_persists_immediately_but_enqueues_later() -> None:
    queue = InMemoryJobQueue()
    repo = FakeJobRepository()
    scheduler = JobScheduler(queue, repo)
    job = _job()

    await scheduler.schedule_delay(job, 0.1)

    assert repo.jobs[job.id] is job  # visible immediately, as PENDING
    assert job.scheduled_at is not None
    assert queue.qsize() == 0  # not enqueued yet

    await asyncio.sleep(0.2)
    assert queue.qsize() == 1


@pytest.mark.asyncio
async def test_schedule_at_a_past_datetime_enqueues_immediately() -> None:
    queue = InMemoryJobQueue()
    repo = FakeJobRepository()
    scheduler = JobScheduler(queue, repo)
    job = _job()

    await scheduler.schedule_at(job, datetime.now(UTC) - timedelta(seconds=5))
    await asyncio.sleep(0.05)

    assert queue.qsize() == 1


@pytest.mark.asyncio
async def test_schedule_at_a_future_datetime_delays_enqueue() -> None:
    queue = InMemoryJobQueue()
    repo = FakeJobRepository()
    scheduler = JobScheduler(queue, repo)
    job = _job()

    await scheduler.schedule_at(job, datetime.now(UTC) + timedelta(seconds=0.15))
    assert queue.qsize() == 0

    await asyncio.sleep(0.3)
    assert queue.qsize() == 1
