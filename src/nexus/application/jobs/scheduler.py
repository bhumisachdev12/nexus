import asyncio
from datetime import UTC, datetime, timedelta

from nexus.core.entities.job import Job
from nexus.core.ports.job_queue import JobQueue
from nexus.core.ports.job_repository import JobRepository


class JobScheduler:
    """Decides *when* a job becomes eligible to run; `JobQueue` only decides
    *how* it's handed to a worker once it is.

    "Run immediately" enqueues straight away; "delay"/"schedule at" record
    the job now (so it's visible via `JobRepository` immediately, as
    PENDING) and enqueue it later via a held background task. Deliberately
    no cron/recurring support yet — `schedule_at`/`schedule_delay` taking a
    single future moment is the extension point a recurring scheduler
    would build on later, not something this phase needs to anticipate
    further than that.
    """

    def __init__(self, queue: JobQueue, job_repository: JobRepository) -> None:
        self._queue = queue
        self._repository = job_repository
        self._pending_delays: set[asyncio.Task] = set()

    async def run_now(self, job: Job) -> Job:
        await self._repository.create(job)
        await self._queue.enqueue(job)
        return job

    async def schedule_delay(self, job: Job, delay_seconds: float) -> Job:
        job.scheduled_at = datetime.now(UTC) + timedelta(seconds=delay_seconds)
        await self._repository.create(job)
        self._spawn_delayed_enqueue(job, delay_seconds)
        return job

    async def schedule_at(self, job: Job, when: datetime) -> Job:
        job.scheduled_at = when
        await self._repository.create(job)
        delay_seconds = max(0.0, (when - datetime.now(UTC)).total_seconds())
        self._spawn_delayed_enqueue(job, delay_seconds)
        return job

    def _spawn_delayed_enqueue(self, job: Job, delay_seconds: float) -> None:
        task = asyncio.create_task(self._enqueue_after_delay(job, delay_seconds))
        self._pending_delays.add(task)
        task.add_done_callback(self._pending_delays.discard)

    async def _enqueue_after_delay(self, job: Job, delay_seconds: float) -> None:
        if delay_seconds > 0:
            await asyncio.sleep(delay_seconds)
        await self._queue.enqueue(job)
