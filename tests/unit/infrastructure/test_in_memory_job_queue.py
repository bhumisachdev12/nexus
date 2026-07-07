import asyncio
from uuid import uuid4

import pytest

from nexus.core.entities.job import Job
from nexus.core.ports.job_queue import QueueShutdownError
from nexus.infrastructure.jobs.queue import InMemoryJobQueue


def _job(job_type: str = "test") -> Job:
    return Job(id=uuid4(), type=job_type)


@pytest.mark.asyncio
async def test_enqueue_then_dequeue_returns_the_same_job() -> None:
    queue = InMemoryJobQueue()
    job = _job()

    await queue.enqueue(job)
    dequeued = await queue.dequeue()

    assert dequeued is job


@pytest.mark.asyncio
async def test_fifo_ordering() -> None:
    queue = InMemoryJobQueue()
    first, second = _job("first"), _job("second")

    await queue.enqueue(first)
    await queue.enqueue(second)

    assert (await queue.dequeue()).type == "first"
    assert (await queue.dequeue()).type == "second"


@pytest.mark.asyncio
async def test_qsize_reflects_pending_items() -> None:
    queue = InMemoryJobQueue()
    assert queue.qsize() == 0

    await queue.enqueue(_job())
    assert queue.qsize() == 1

    await queue.dequeue()
    assert queue.qsize() == 0


@pytest.mark.asyncio
async def test_bounded_queue_applies_backpressure() -> None:
    queue = InMemoryJobQueue(max_size=1)
    await queue.enqueue(_job())

    blocked = asyncio.create_task(queue.enqueue(_job()))
    await asyncio.sleep(0.05)
    assert not blocked.done()

    await queue.dequeue()
    await asyncio.wait_for(blocked, timeout=1.0)
    assert blocked.done()


@pytest.mark.asyncio
async def test_shutdown_signals_every_waiting_worker() -> None:
    queue = InMemoryJobQueue()

    async def worker() -> str:
        try:
            await queue.dequeue()
            return "got a job"
        except QueueShutdownError:
            return "shut down"

    workers = [asyncio.create_task(worker()) for _ in range(3)]
    await asyncio.sleep(0.05)
    await queue.shutdown(worker_count=3)

    results = await asyncio.gather(*workers)
    assert results == ["shut down", "shut down", "shut down"]
