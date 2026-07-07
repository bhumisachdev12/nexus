from collections.abc import Callable
from typing import Any

from nexus.infrastructure.mcp.models import (
    MCPConnectionError,
    MCPError,
    MCPServerInfo,
    MCPToolDescriptor,
    MCPUnsupportedCapabilityError,
)
from nexus.infrastructure.mcp.session import MCPSession
from nexus.infrastructure.mcp.transport import MCPTransport

TransportFactory = Callable[[], MCPTransport]


class MCPClient:
    """Manages the connection lifecycle for one MCP server.

    Holds a `TransportFactory` (builds a fresh `MCPTransport`) rather than
    a single transport instance, so reconnecting after a drop means
    building a brand-new transport + session instead of reusing a dead
    connection. Requires an explicit `connect()` before use — it does not
    lazily connect on the first tool call, only *reconnects* a connection
    that was established and then dropped.
    """

    def __init__(
        self,
        server_name: str,
        transport_factory: TransportFactory,
        max_reconnect_attempts: int = 3,
    ) -> None:
        self._server_name = server_name
        self._transport_factory = transport_factory
        self._max_reconnect_attempts = max_reconnect_attempts
        self._session: MCPSession | None = None

    @property
    def server_name(self) -> str:
        return self._server_name

    @property
    def is_connected(self) -> bool:
        return self._session is not None and self._session.is_connected

    async def connect(self) -> MCPServerInfo:
        transport = self._transport_factory()
        await transport.connect()
        session = MCPSession(self._server_name, transport)
        info = await session.initialize()
        if "tools" not in info.capabilities:
            await session.close()
            raise MCPUnsupportedCapabilityError(
                f"Server '{self._server_name}' does not advertise the 'tools' capability"
            )
        self._session = session
        return info

    async def discover_tools(self) -> list[MCPToolDescriptor]:
        session = self._require_session()
        try:
            return await session.list_tools()
        except MCPConnectionError:
            await self._reconnect()
            return await self._require_session().list_tools()

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        session = self._require_session()
        try:
            return await session.call_tool(name, arguments)
        except MCPConnectionError:
            await self._reconnect()
            return await self._require_session().call_tool(name, arguments)

    async def health_check(self) -> bool:
        if not self.is_connected:
            return False
        return await self._require_session().ping()

    async def disconnect(self) -> None:
        if self._session is not None:
            await self._session.close()
            self._session = None

    async def _reconnect(self) -> None:
        await self.disconnect()
        last_error: Exception | None = None
        for _ in range(self._max_reconnect_attempts):
            try:
                await self.connect()
                return
            except MCPError as exc:
                last_error = exc
        raise MCPConnectionError(
            f"Failed to reconnect to '{self._server_name}' after "
            f"{self._max_reconnect_attempts} attempts: {last_error}"
        )

    def _require_session(self) -> MCPSession:
        if self._session is None:
            raise MCPConnectionError(f"Not connected to '{self._server_name}'")
        return self._session
