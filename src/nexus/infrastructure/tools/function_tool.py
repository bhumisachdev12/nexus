import asyncio
import inspect
from collections.abc import Awaitable, Callable
from typing import Any

from nexus.core.entities.tool import ToolSpec

SyncToolFn = Callable[[dict[str, Any]], Any]
AsyncToolFn = Callable[[dict[str, Any]], Awaitable[Any]]


class FunctionTool:
    """Adapts a plain function — sync or async — into the `Tool` port.

    This is the primary way to add a new local tool: write a function
    that takes the arguments dict and returns a result, describe it with
    a `ToolSpec`, wrap it here, and register it (see docs/adding_tools.md).
    A synchronous function is offloaded to a thread automatically, so
    `ToolExecutor` never needs to know or care which kind backs a given
    tool — the `Tool` port stays uniformly async either way.
    """

    def __init__(self, spec: ToolSpec, fn: SyncToolFn | AsyncToolFn) -> None:
        self.spec = spec
        self._fn = fn
        self._is_async = inspect.iscoroutinefunction(fn)

    async def run(self, arguments: dict[str, Any]) -> Any:
        if self._is_async:
            return await self._fn(arguments)
        return await asyncio.to_thread(self._fn, arguments)
