from nexus.application.tools.tool_registry import ToolRegistry
from nexus.infrastructure.mcp.adapters.tool_adapter import MCPToolAdapter
from nexus.infrastructure.mcp.client import MCPClient
from nexus.infrastructure.mcp.models import (
    MCPServerAlreadyRegisteredError,
    MCPServerInfo,
    MCPServerNotFoundError,
)


class MCPRegistry:
    """Coordinates every connected MCP server and syncs their tools into `ToolRegistry`.

    This is the seam between "the MCP world" (client/session/transport) and
    "the Nexus tool world" (`application.tools.ToolRegistry`) — the only
    class that constructs `MCPToolAdapter`s and registers them, so nothing
    else in `application/` ever needs to know MCP exists.
    """

    def __init__(self, tool_registry: ToolRegistry) -> None:
        self._tool_registry = tool_registry
        self._clients: dict[str, MCPClient] = {}
        self._registered_tool_names: dict[str, list[str]] = {}

    def list_servers(self) -> list[str]:
        return list(self._clients.keys())

    def list_tools(self, server_name: str) -> list[str]:
        """Tool names currently registered for `server_name`, as of the last
        `add_server`/`sync_tools` call — exposes the same bookkeeping
        `_drop_stale_tools` already maintains, with no rediscovery call.
        """
        self._require_client(server_name)
        return list(self._registered_tool_names.get(server_name, []))

    async def reconnect(self, server_name: str) -> MCPServerInfo:
        """Re-establish an existing server's connection and re-sync its tools —
        for a client that dropped (or is suspected unhealthy), as distinct
        from `add_server` (a brand-new client) or `remove_server`+`add_server`
        (which would lose the registration if reconnecting fails).
        """
        client = self._require_client(server_name)
        info = await client.connect()
        await self.sync_tools(server_name)
        return info

    async def add_server(self, server_name: str, client: MCPClient) -> MCPServerInfo:
        if server_name in self._clients:
            raise MCPServerAlreadyRegisteredError(server_name)

        info = await client.connect()
        self._clients[server_name] = client
        await self.sync_tools(server_name)
        return info

    async def remove_server(self, server_name: str) -> None:
        client = self._require_client(server_name)
        for tool_name in self._registered_tool_names.pop(server_name, []):
            self._tool_registry.unregister(tool_name)
        await client.disconnect()
        del self._clients[server_name]

    async def sync_tools(self, server_name: str) -> list[str]:
        """Re-discover a server's tools and (re-)register them; returns their names."""
        client = self._require_client(server_name)
        descriptors = await client.discover_tools()

        registered_names = []
        for descriptor in descriptors:
            adapter = MCPToolAdapter(server_name, descriptor, client)
            self._tool_registry.register(adapter, replace=True)
            registered_names.append(adapter.spec.name)

        self._drop_stale_tools(server_name, still_present=registered_names)
        self._registered_tool_names[server_name] = registered_names
        return registered_names

    async def health_check_all(self) -> dict[str, bool]:
        return {name: await client.health_check() for name, client in self._clients.items()}

    def _drop_stale_tools(self, server_name: str, *, still_present: list[str]) -> None:
        previous = self._registered_tool_names.get(server_name, [])
        for tool_name in previous:
            if tool_name not in still_present:
                self._tool_registry.unregister(tool_name)

    def _require_client(self, server_name: str) -> MCPClient:
        client = self._clients.get(server_name)
        if client is None:
            raise MCPServerNotFoundError(server_name)
        return client
