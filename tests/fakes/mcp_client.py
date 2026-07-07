from typing import Any

from nexus.infrastructure.mcp.models import MCPServerInfo, MCPToolDescriptor


class FakeMCPClient:
    """MCPClient test double for MCPRegistry unit tests."""

    def __init__(
        self,
        server_name: str,
        tools: list[MCPToolDescriptor] | None = None,
        server_info: MCPServerInfo | None = None,
    ) -> None:
        self.server_name = server_name
        self.tools = tools or []
        self._server_info = server_info or MCPServerInfo(
            name=server_name, protocol_version="2025-06-18", capabilities={"tools": {}}
        )
        self.connected = False
        self.disconnected_count = 0
        self.health = True
        self.call_log: list[tuple[str, dict[str, Any]]] = []

    @property
    def is_connected(self) -> bool:
        return self.connected

    async def connect(self) -> MCPServerInfo:
        self.connected = True
        return self._server_info

    async def discover_tools(self) -> list[MCPToolDescriptor]:
        return self.tools

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        self.call_log.append((name, arguments))
        return {"text": f"called {name}"}

    async def health_check(self) -> bool:
        return self.health

    async def disconnect(self) -> None:
        self.connected = False
        self.disconnected_count += 1
