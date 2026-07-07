import asyncio
from typing import Any

from nexus.core.entities.tool import ToolSpec


def make_spec(**overrides: Any) -> ToolSpec:
    """A permissive ToolSpec for tests that don't care about schema details."""
    defaults: dict[str, Any] = {
        "name": "fake_tool",
        "description": "A fake tool for tests.",
        "category": "test",
        "parameters_schema": {"type": "object"},
        "result_schema": {"type": "object"},
        "timeout_seconds": 5.0,
    }
    defaults.update(overrides)
    return ToolSpec(**defaults)


class FakeTool:
    """Tool test double with fully controllable behavior."""

    def __init__(
        self,
        spec: ToolSpec | None = None,
        *,
        result: Any = None,
        raise_exc: Exception | None = None,
        sleep_seconds: float = 0.0,
        fail_times: int = 0,
    ) -> None:
        self.spec = spec or make_spec()
        self._result = result if result is not None else {}
        self._raise_exc = raise_exc
        self._sleep_seconds = sleep_seconds
        self._fail_times = fail_times
        self.call_count = 0

    async def run(self, arguments: dict[str, Any]) -> Any:
        self.call_count += 1
        if self._sleep_seconds:
            await asyncio.sleep(self._sleep_seconds)
        if self.call_count <= self._fail_times:
            raise RuntimeError("simulated transient failure")
        if self._raise_exc is not None:
            raise self._raise_exc
        return self._result
