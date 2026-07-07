from typing import Protocol

from nexus.core.entities.job import Job


class QueueShutdownError(Exception):
    """Raised by `dequeue()` once the queue has been told to shut down and drains empty.

    A structured signal rather than a nullable return, so "the queue is
    done" can't be silently confused with "there happened to be no job."
    """


class JobQueue(Protocol):
    """A generic in-process FIFO for `Job`s.

    Deliberately a port, not just a concrete `asyncio.Queue` usage —
    nothing today needs a distributed queue (explicitly out of scope for
    this phase), but keeping this behind a Protocol means swapping the
    in-process implementation for one later doesn't touch anything that
    calls `enqueue`/`dequeue`.
    """

    async def enqueue(self, job: Job) -> None: ...

    async def dequeue(self) -> Job:
        """Wait for and return the next job. Raises `QueueShutdownError` once shut down."""
        ...

    async def shutdown(self, *, worker_count: int = 1) -> None:
        """Signal every one of `worker_count` waiting consumers to stop via `QueueShutdownError`."""
        ...

    def qsize(self) -> int: ...
