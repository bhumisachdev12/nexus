import pytest

from nexus.infrastructure.mcp.client import MCPClient
from nexus.infrastructure.mcp.models import MCPConnectionError, MCPUnsupportedCapabilityError
from tests.fakes.mcp_transport import FakeTransport

_INIT_RESPONSE = {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}}}


def _transport_factory(transport: FakeTransport):
    return lambda: transport


@pytest.mark.asyncio
async def test_connect_returns_server_info_and_marks_connected() -> None:
    transport = FakeTransport(responses={"initialize": _INIT_RESPONSE})
    client = MCPClient("test-server", _transport_factory(transport))

    info = await client.connect()

    assert info.name == "test-server"
    assert client.is_connected is True


@pytest.mark.asyncio
async def test_connect_raises_when_tools_capability_missing() -> None:
    transport = FakeTransport(
        responses={"initialize": {"protocolVersion": "2025-06-18", "capabilities": {}}}
    )
    client = MCPClient("test-server", _transport_factory(transport))

    with pytest.raises(MCPUnsupportedCapabilityError):
        await client.connect()
    assert client.is_connected is False


@pytest.mark.asyncio
async def test_call_tool_before_connect_raises_immediately_without_reconnecting() -> None:
    transport = FakeTransport(responses={"initialize": _INIT_RESPONSE})
    client = MCPClient("test-server", _transport_factory(transport))

    with pytest.raises(MCPConnectionError):
        await client.call_tool("echo", {})

    assert transport.requests == []  # never even attempted a connection


@pytest.mark.asyncio
async def test_call_tool_reconnects_once_after_a_dropped_connection() -> None:
    dead_transport = FakeTransport(
        responses={"initialize": _INIT_RESPONSE}, disconnect_after_calls=1
    )
    fresh_transport = FakeTransport(
        responses={
            "initialize": _INIT_RESPONSE,
            "tools/call": {"content": [{"type": "text", "text": "ok"}], "isError": False},
        }
    )
    transports = iter([dead_transport, fresh_transport])
    client = MCPClient("test-server", lambda: next(transports))

    await client.connect()
    result = await client.call_tool("echo", {"text": "hi"})

    assert result["text"] == "ok"
    assert client.is_connected is True


@pytest.mark.asyncio
async def test_discover_tools_returns_descriptors() -> None:
    transport = FakeTransport(
        responses={
            "initialize": _INIT_RESPONSE,
            "tools/list": {
                "tools": [
                    {"name": "echo", "description": "Echo", "inputSchema": {"type": "object"}}
                ]
            },
        }
    )
    client = MCPClient("test-server", _transport_factory(transport))
    await client.connect()

    tools = await client.discover_tools()

    assert [t.name for t in tools] == ["echo"]


@pytest.mark.asyncio
async def test_health_check_false_when_never_connected() -> None:
    transport = FakeTransport()
    client = MCPClient("test-server", _transport_factory(transport))

    assert await client.health_check() is False


@pytest.mark.asyncio
async def test_health_check_true_when_connected_and_pingable() -> None:
    transport = FakeTransport(responses={"initialize": _INIT_RESPONSE, "ping": {}})
    client = MCPClient("test-server", _transport_factory(transport))
    await client.connect()

    assert await client.health_check() is True


@pytest.mark.asyncio
async def test_disconnect_resets_connection_state() -> None:
    transport = FakeTransport(responses={"initialize": _INIT_RESPONSE})
    client = MCPClient("test-server", _transport_factory(transport))
    await client.connect()

    await client.disconnect()

    assert client.is_connected is False
