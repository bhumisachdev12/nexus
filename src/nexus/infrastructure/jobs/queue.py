import asyncio

from nexus.core.entities.job import Job
from nexus.core.ports.job_queue import QueueShutdownError

_SHUTDOWN = object()


class InMemoryJobQueue:
    """JobQueue implementation over `asyncio.Queue` — in-process only, per this phase's scope.

    Python 3.12 has no `asyncio.QueueShutDown` (added in 3.13), so graceful
    shutdown is implemented with the classic pre-3.13 pattern: push one
    sentinel per waiting worker, and have `dequeue()` translate a sentinel
    into `QueueShutdownError` rather than ever returning it as a job.
    """

    def __init__(self, max_size: int = 0) -> None:
        self._queue: asyncio.Queue = asyncio.Queue(maxsize=max_size)

    async def enqueue(self, job: Job) -> None:
        await self._queue.put(job)

    async def dequeue(self) -> Job:
        item = await self._queue.get()
        if item is _SHUTDOWN:
            raise QueueShutdownError()
        return item

    async def shutdown(self, *, worker_count: int = 1) -> None:
        for _ in range(worker_count):
            await self._queue.put(_SHUTDOWN)

    def qsize(self) -> int:
        return self._queue.qsize()
