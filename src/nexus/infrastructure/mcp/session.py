from typing import Any

from nexus.infrastructure.mcp.models import (
    MCP_PROTOCOL_VERSION,
    MCPMalformedSchemaError,
    MCPServerInfo,
    MCPToolDescriptor,
    MCPToolExecutionError,
)
from nexus.infrastructure.mcp.transport import MCPTransport

_CLIENT_INFO = {"name": "nexus", "version": "0.1.0"}


class MCPSession:
    """One live session with a single MCP server: handshake, discovery, invocation.

    Knows nothing about *which* transport it's using beyond the
    `MCPTransport` Protocol, and nothing about how discovered tools get
    wired into Nexus's `ToolRegistry` — that's `MCPRegistry`'s job.
    """

    def __init__(self, server_name: str, transport: MCPTransport) -> None:
        self._server_name = server_name
        self._transport = transport
        self._server_info: MCPServerInfo | None = None

    @property
    def server_name(self) -> str:
        return self._server_name

    @property
    def is_connected(self) -> bool:
        return self._transport.is_connected

    async def initialize(self) -> MCPServerInfo:
        result = await self._transport.send_request(
            "initialize",
            {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": _CLIENT_INFO,
            },
        )
        self._server_info = MCPServerInfo(
            name=self._server_name,
            protocol_version=result.get("protocolVersion", "unknown"),
            capabilities=result.get("capabilities", {}),
        )
        return self._server_info

    async def list_tools(self) -> list[MCPToolDescriptor]:
        result = await self._transport.send_request("tools/list", {})
        return [_parse_tool_descriptor(raw) for raw in result.get("tools", [])]

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        result = await self._transport.send_request(
            "tools/call", {"name": name, "arguments": arguments}
        )
        if result.get("isError"):
            raise MCPToolExecutionError(_extract_text(result) or f"Tool '{name}' failed")
        return _extract_content(result)

    async def ping(self) -> bool:
        try:
            await self._transport.send_request("ping", {})
            return True
        except Exception:
            return False

    async def close(self) -> None:
        await self._transport.close()


def _parse_tool_descriptor(raw: dict[str, Any]) -> MCPToolDescriptor:
    try:
        return MCPToolDescriptor(
            name=raw["name"],
            description=raw.get("description", ""),
            input_schema=raw["inputSchema"],
        )
    except (KeyError, TypeError) as exc:
        raise MCPMalformedSchemaError(f"Malformed tool descriptor: {raw!r}") from exc


def _extract_content(result: dict[str, Any]) -> dict[str, Any]:
    blocks = result.get("content", [])
    text = _extract_text(result)
    return {"content": blocks, "text": text}


def _extract_text(result: dict[str, Any]) -> str:
    blocks = result.get("content", [])
    text_parts = [block["text"] for block in blocks if block.get("type") == "text"]
    return "\n".join(text_parts)
