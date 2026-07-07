import asyncio

from nexus.application.jobs.runner import BackgroundJobRunner
from nexus.core.ports.job_queue import JobQueue, QueueShutdownError

DEFAULT_WORKER_COUNT = 2


class JobWorkerPool:
    """Owns N worker coroutines pulling from a `JobQueue` and executing via `BackgroundJobRunner`.

    "Multiple workers, configurable worker count" (requirement 3) lives
    here rather than inside the queue itself: the queue is a pure FIFO
    primitive, and how many consumers pull from it is an orchestration
    concern, not the queue's.
    """

    def __init__(
        self,
        queue: JobQueue,
        runner: BackgroundJobRunner,
        *,
        worker_count: int = DEFAULT_WORKER_COUNT,
    ) -> None:
        self._queue = queue
        self._runner = runner
        self._worker_count = worker_count
        self._workers: list[asyncio.Task] = []

    @property
    def is_running(self) -> bool:
        return len(self._workers) > 0

    async def start(self) -> None:
        if self.is_running:
            return
        self._workers = [
            asyncio.create_task(self._worker_loop()) for _ in range(self._worker_count)
        ]

    async def shutdown(self) -> None:
        if not self.is_running:
            return
        await self._queue.shutdown(worker_count=self._worker_count)
        await asyncio.gather(*self._workers, return_exceptions=True)
        self._workers = []

    async def _worker_loop(self) -> None:
        while True:
            try:
                job = await self._queue.dequeue()
            except QueueShutdownError:
                return
            await self._runner.run(job)
