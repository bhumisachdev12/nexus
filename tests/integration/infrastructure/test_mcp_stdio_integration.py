import sys
from pathlib import Path

import pytest

from nexus.application.tools.tool_executor import ToolExecutor
from nexus.application.tools.tool_registry import ToolRegistry
from nexus.infrastructure.mcp.client import MCPClient
from nexus.infrastructure.mcp.registry import MCPRegistry
from nexus.infrastructure.mcp.transport import StdioTransport

FAKE_SERVER_SCRIPT = Path(__file__).resolve().parents[2] / "fixtures" / "fake_mcp_server.py"


def _make_client() -> MCPClient:
    return MCPClient(
        "fake-server",
        lambda: StdioTransport(command=[sys.executable, str(FAKE_SERVER_SCRIPT)]),
    )


@pytest.mark.asyncio
async def test_connect_performs_a_real_handshake_over_stdio() -> None:
    client = _make_client()
    try:
        info = await client.connect()
        assert info.name == "fake-server"
        assert "tools" in info.capabilities
    finally:
        await client.disconnect()


@pytest.mark.asyncio
async def test_discover_tools_over_the_real_stdio_transport() -> None:
    client = _make_client()
    try:
        await client.connect()
        tools = await client.discover_tools()
        assert {t.name for t in tools} == {"echo", "fail"}
    finally:
        await client.disconnect()


@pytest.mark.asyncio
async def test_call_tool_over_the_real_stdio_transport() -> None:
    client = _make_client()
    try:
        await client.connect()
        result = await client.call_tool("echo", {"text": "hello mcp"})
        assert result["text"] == "hello mcp"
    finally:
        await client.disconnect()


@pytest.mark.asyncio
async def test_health_check_over_the_real_stdio_transport() -> None:
    client = _make_client()
    try:
        await client.connect()
        assert await client.health_check() is True
    finally:
        await client.disconnect()


@pytest.mark.asyncio
async def test_health_check_false_after_disconnect() -> None:
    client = _make_client()
    await client.connect()
    await client.disconnect()

    assert await client.health_check() is False


@pytest.mark.asyncio
async def test_full_stack_registers_and_executes_mcp_tools_through_tool_executor() -> None:
    tool_registry = ToolRegistry()
    mcp_registry = MCPRegistry(tool_registry)
    executor = ToolExecutor(tool_registry)
    client = _make_client()

    try:
        await mcp_registry.add_server("fake-server", client)

        names = {spec.name for spec in tool_registry.list_tools()}
        assert names == {"fake-server.echo", "fake-server.fail"}

        success_result = await executor.execute("fake-server.echo", {"text": "via executor"})
        assert success_result.success is True
        assert success_result.output["text"] == "via executor"

        failure_result = await executor.execute("fake-server.fail", {})
        assert failure_result.success is False
        assert failure_result.error.code == "execution_failed"
    finally:
        await mcp_registry.remove_server("fake-server")
