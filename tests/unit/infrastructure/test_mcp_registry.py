import pytest

from nexus.application.tools.tool_registry import ToolRegistry
from nexus.core.exceptions import ToolNotFoundError
from nexus.infrastructure.mcp.models import (
    MCPServerAlreadyRegisteredError,
    MCPServerNotFoundError,
    MCPToolDescriptor,
)
from nexus.infrastructure.mcp.registry import MCPRegistry
from tests.fakes.mcp_client import FakeMCPClient


def _tool(name: str) -> MCPToolDescriptor:
    return MCPToolDescriptor(name=name, description=f"{name} tool", input_schema={"type": "object"})


@pytest.mark.asyncio
async def test_add_server_connects_and_registers_qualified_tool_names() -> None:
    tool_registry = ToolRegistry()
    registry = MCPRegistry(tool_registry)
    client = FakeMCPClient("github", tools=[_tool("create_issue"), _tool("list_issues")])

    await registry.add_server("github", client)

    assert client.connected is True
    names = {spec.name for spec in tool_registry.list_tools()}
    assert names == {"github.create_issue", "github.list_issues"}
    assert registry.list_servers() == ["github"]


@pytest.mark.asyncio
async def test_add_server_twice_raises_already_registered() -> None:
    tool_registry = ToolRegistry()
    registry = MCPRegistry(tool_registry)
    await registry.add_server("github", FakeMCPClient("github"))

    with pytest.raises(MCPServerAlreadyRegisteredError):
        await registry.add_server("github", FakeMCPClient("github"))


@pytest.mark.asyncio
async def test_remove_server_unregisters_its_tools_and_disconnects() -> None:
    tool_registry = ToolRegistry()
    registry = MCPRegistry(tool_registry)
    client = FakeMCPClient("github", tools=[_tool("create_issue")])
    await registry.add_server("github", client)

    await registry.remove_server("github")

    assert client.disconnected_count == 1
    assert registry.list_servers() == []
    with pytest.raises(ToolNotFoundError):
        tool_registry.get("github.create_issue")


@pytest.mark.asyncio
async def test_remove_unknown_server_raises_not_found() -> None:
    registry = MCPRegistry(ToolRegistry())

    with pytest.raises(MCPServerNotFoundError):
        await registry.remove_server("unknown")


@pytest.mark.asyncio
async def test_sync_tools_registers_new_and_drops_stale_tools() -> None:
    tool_registry = ToolRegistry()
    registry = MCPRegistry(tool_registry)
    client = FakeMCPClient("github", tools=[_tool("create_issue")])
    await registry.add_server("github", client)

    client.tools = [_tool("list_issues")]
    await registry.sync_tools("github")

    names = {spec.name for spec in tool_registry.list_tools()}
    assert names == {"github.list_issues"}
    with pytest.raises(ToolNotFoundError):
        tool_registry.get("github.create_issue")


@pytest.mark.asyncio
async def test_health_check_all_aggregates_across_servers() -> None:
    tool_registry = ToolRegistry()
    registry = MCPRegistry(tool_registry)
    healthy = FakeMCPClient("healthy-server")
    unhealthy = FakeMCPClient("unhealthy-server")
    unhealthy.health = False
    await registry.add_server("healthy-server", healthy)
    await registry.add_server("unhealthy-server", unhealthy)

    statuses = await registry.health_check_all()

    assert statuses == {"healthy-server": True, "unhealthy-server": False}


@pytest.mark.asyncio
async def test_list_tools_returns_currently_registered_names() -> None:
    registry = MCPRegistry(ToolRegistry())
    client = FakeMCPClient("github", tools=[_tool("create_issue")])
    await registry.add_server("github", client)

    assert registry.list_tools("github") == ["github.create_issue"]


def test_list_tools_for_unknown_server_raises() -> None:
    registry = MCPRegistry(ToolRegistry())

    with pytest.raises(MCPServerNotFoundError):
        registry.list_tools("nonexistent")


@pytest.mark.asyncio
async def test_reconnect_reestablishes_connection_and_resyncs_tools() -> None:
    registry = MCPRegistry(ToolRegistry())
    client = FakeMCPClient("github", tools=[_tool("create_issue")])
    await registry.add_server("github", client)
    client.connected = False
    client.tools = [_tool("create_issue"), _tool("list_issues")]

    await registry.reconnect("github")

    assert client.connected is True
    assert registry.list_tools("github") == ["github.create_issue", "github.list_issues"]


@pytest.mark.asyncio
async def test_reconnect_unknown_server_raises() -> None:
    registry = MCPRegistry(ToolRegistry())

    with pytest.raises(MCPServerNotFoundError):
        await registry.reconnect("nonexistent")
