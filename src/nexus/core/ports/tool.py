from typing import Any, Protocol

from nexus.core.entities.tool import ToolSpec


class Tool(Protocol):
    """A single capability Nexus can invoke — the only interface `ToolExecutor` knows.

    Deliberately minimal: one attribute, one async method. A local Python
    function, a filesystem reader, and a future MCP-backed tool all
    implement this same shape, so `application/tools` never needs to know
    which kind it's holding (see docs/adding_tools.md).
    """

    spec: ToolSpec

    async def run(self, arguments: dict[str, Any]) -> Any:
        """Execute the tool and return its raw result (or raise on failure).

        Validation, permission checks, timeouts, retries, and structured
        error reporting are `ToolExecutor`'s job, not the tool's — a `Tool`
        implementation should just do the work.
        """
        ...
