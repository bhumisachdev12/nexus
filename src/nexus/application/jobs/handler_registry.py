from collections.abc import Awaitable, Callable
from typing import Any

from nexus.core.exceptions import JobHandlerNotFoundError

JobHandler = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]
"""A handler takes a job's payload dict and returns a JSON-serializable result dict."""


class JobHandlerRegistry:
    """Maps a job's `type` string to the handler that executes it.

    Mirrors `ToolRegistry`'s shape (Phase 3) — registration + lookup, no
    execution policy here (that's `BackgroundJobRunner`'s job).
    """

    def __init__(self) -> None:
        self._handlers: dict[str, JobHandler] = {}

    def register(self, job_type: str, handler: JobHandler) -> None:
        self._handlers[job_type] = handler

    def get(self, job_type: str) -> JobHandler:
        handler = self._handlers.get(job_type)
        if handler is None:
            raise JobHandlerNotFoundError(job_type)
        return handler

    def list_types(self) -> list[str]:
        return list(self._handlers.keys())
