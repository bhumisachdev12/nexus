import pytest

from nexus.infrastructure.mcp.models import MCPMalformedSchemaError, MCPToolExecutionError
from nexus.infrastructure.mcp.session import MCPSession
from tests.fakes.mcp_transport import FakeTransport


@pytest.mark.asyncio
async def test_initialize_parses_server_info() -> None:
    transport = FakeTransport(
        responses={
            "initialize": {
                "protocolVersion": "2025-06-18",
                "capabilities": {"tools": {}},
            }
        }
    )
    await transport.connect()
    session = MCPSession("test-server", transport)

    info = await session.initialize()

    assert info.name == "test-server"
    assert info.protocol_version == "2025-06-18"
    assert info.capabilities == {"tools": {}}


@pytest.mark.asyncio
async def test_list_tools_parses_valid_descriptors() -> None:
    transport = FakeTransport(
        responses={
            "tools/list": {
                "tools": [
                    {
                        "name": "echo",
                        "description": "Echo input",
                        "inputSchema": {"type": "object"},
                    }
                ]
            }
        }
    )
    await transport.connect()
    session = MCPSession("test-server", transport)

    tools = await session.list_tools()

    assert len(tools) == 1
    assert tools[0].name == "echo"
    assert tools[0].input_schema == {"type": "object"}


@pytest.mark.asyncio
async def test_list_tools_raises_on_malformed_descriptor() -> None:
    transport = FakeTransport(
        responses={"tools/list": {"tools": [{"description": "missing name and schema"}]}}
    )
    await transport.connect()
    session = MCPSession("test-server", transport)

    with pytest.raises(MCPMalformedSchemaError):
        await session.list_tools()


@pytest.mark.asyncio
async def test_call_tool_returns_extracted_content_on_success() -> None:
    transport = FakeTransport(
        responses={
            "tools/call": {
                "content": [{"type": "text", "text": "hello"}],
                "isError": False,
            }
        }
    )
    await transport.connect()
    session = MCPSession("test-server", transport)

    result = await session.call_tool("echo", {"text": "hello"})

    assert result["text"] == "hello"
    assert result["content"] == [{"type": "text", "text": "hello"}]


@pytest.mark.asyncio
async def test_call_tool_raises_on_server_reported_error() -> None:
    transport = FakeTransport(
        responses={
            "tools/call": {
                "content": [{"type": "text", "text": "boom"}],
                "isError": True,
            }
        }
    )
    await transport.connect()
    session = MCPSession("test-server", transport)

    with pytest.raises(MCPToolExecutionError, match="boom"):
        await session.call_tool("echo", {})


@pytest.mark.asyncio
async def test_ping_returns_true_on_success() -> None:
    transport = FakeTransport(responses={"ping": {}})
    await transport.connect()
    session = MCPSession("test-server", transport)

    assert await session.ping() is True


@pytest.mark.asyncio
async def test_ping_returns_false_on_failure() -> None:
    transport = FakeTransport(responses={})
    await transport.connect()
    session = MCPSession("test-server", transport)

    assert await session.ping() is False


@pytest.mark.asyncio
async def test_close_closes_the_transport() -> None:
    transport = FakeTransport()
    await transport.connect()
    session = MCPSession("test-server", transport)

    await session.close()

    assert session.is_connected is False
