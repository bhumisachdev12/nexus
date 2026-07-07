from dataclasses import dataclass
from typing import Any

MCP_PROTOCOL_VERSION = "2025-06-18"


@dataclass
class MCPToolDescriptor:
    """One tool as advertised by an MCP server's `tools/list` response."""

    name: str
    description: str
    input_schema: dict[str, Any]


@dataclass
class MCPServerInfo:
    """What an MCP server reported during the `initialize` handshake."""

    name: str
    protocol_version: str
    capabilities: dict[str, Any]


class MCPError(Exception):
    """Base class for every error the MCP subsystem can raise.

    Purely an infrastructure concern — nothing outside `infrastructure/mcp`
    is meant to catch these by name. When an `MCPToolAdapter.run()` lets one
    propagate, `ToolExecutor` wraps it as a generic `ToolExecutionFailedError`
    exactly like it would any other tool's exception (see adapters/tool_adapter.py).
    """


class MCPConnectionError(MCPError):
    """Not connected, or connecting/reconnecting to the server failed."""


class MCPProtocolError(MCPError):
    """The server returned a JSON-RPC error or a response Nexus can't parse."""


class MCPMalformedSchemaError(MCPError):
    """A tool descriptor from `tools/list` is missing required fields."""


class MCPTimeoutError(MCPError):
    """A request to the server did not complete within its timeout."""


class MCPToolExecutionError(MCPError):
    """The server itself reported the tool call failed (`isError: true`)."""


class MCPUnsupportedCapabilityError(MCPError):
    """The server doesn't advertise a capability Nexus requires (e.g. `tools`)."""


class MCPServerAlreadyRegisteredError(MCPError):
    def __init__(self, server_name: str) -> None:
        super().__init__(f"MCP server already registered: {server_name}")
        self.server_name = server_name


class MCPServerNotFoundError(MCPError):
    def __init__(self, server_name: str) -> None:
        super().__init__(f"MCP server not found: {server_name}")
        self.server_name = server_name
