import pytest
from httpx import ASGITransport, AsyncClient

from nexus.application.tools.tool_registry import ToolRegistry
from nexus.infrastructure.mcp.models import MCPToolDescriptor
from nexus.infrastructure.mcp.registry import MCPRegistry
from nexus.interfaces.api.v1 import deps
from nexus.main import app
from tests.fakes.mcp_client import FakeMCPClient


@pytest.fixture
async def registry():
    reg = MCPRegistry(ToolRegistry())
    client = FakeMCPClient(
        "docs-server", tools=[MCPToolDescriptor(name="search", description="", input_schema={})]
    )
    await reg.add_server("docs-server", client)
    app.dependency_overrides[deps.get_mcp_registry] = lambda: reg
    yield reg, client
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_list_mcp_servers_shows_connected_server_and_tools(registry) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/mcp/servers")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["name"] == "docs-server"
    assert body[0]["connected"] is True
    assert body[0]["tools"] == ["docs-server.search"]


@pytest.mark.asyncio
async def test_list_mcp_servers_returns_empty_list_with_no_servers() -> None:
    empty_registry = MCPRegistry(ToolRegistry())
    app.dependency_overrides[deps.get_mcp_registry] = lambda: empty_registry

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/mcp/servers")

    app.dependency_overrides.clear()
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_sync_mcp_server_rediscovers_tools(registry) -> None:
    reg, fake_client = registry
    fake_client.tools.append(
        MCPToolDescriptor(name="fetch", description="", input_schema={})
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/v1/mcp/servers/docs-server/sync")

    assert response.status_code == 200
    assert sorted(response.json()["tools"]) == ["docs-server.fetch", "docs-server.search"]


@pytest.mark.asyncio
async def test_reconnect_mcp_server(registry) -> None:
    reg, fake_client = registry

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/v1/mcp/servers/docs-server/reconnect")

    assert response.status_code == 200
    assert response.json()["connected"] is True


@pytest.mark.asyncio
async def test_reconnect_unknown_server_404s(registry) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/v1/mcp/servers/nonexistent/reconnect")

    assert response.status_code == 404
