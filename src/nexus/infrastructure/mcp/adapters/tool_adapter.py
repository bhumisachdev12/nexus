from typing import Any

from nexus.core.entities.tool import ToolSpec
from nexus.infrastructure.mcp.client import MCPClient
from nexus.infrastructure.mcp.models import MCPToolDescriptor


class MCPToolAdapter:
    """Wraps one MCP server's tool as a Nexus `Tool`.

    This is what makes MCP tools indistinguishable from local ones:
    `ToolExecutor` calls `.run()` exactly as it would on a `FunctionTool`
    or `FilesystemReadTool` — it enforces its own timeout via
    `asyncio.wait_for`, catches whatever this raises, and wraps it as a
    `ToolExecutionFailedError` like any other tool's exception. No branch
    in `ToolExecutor` knows or needs to know an MCP round-trip happened.

    Registered names are qualified as `"{server_name}.{tool_name}"` so two
    servers can each expose a tool with the same local name without colliding.
    """

    def __init__(self, server_name: str, descriptor: MCPToolDescriptor, client: MCPClient) -> None:
        self._client = client
        self._tool_name = descriptor.name
        self.spec = ToolSpec(
            name=f"{server_name}.{descriptor.name}",
            description=descriptor.description,
            category="mcp",
            parameters_schema=descriptor.input_schema,
            # MCP doesn't mandate an output schema the way it does an input
            # one; a permissive schema avoids rejecting valid tool results.
            result_schema={"type": "object"},
            permissions=frozenset({f"mcp:{server_name}"}),
            timeout_seconds=30.0,
        )

    async def run(self, arguments: dict[str, Any]) -> Any:
        return await self._client.call_tool(self._tool_name, arguments)
