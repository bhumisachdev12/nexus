from fastapi import APIRouter

from nexus.interfaces.api.v1.deps import MCPRegistryDep
from nexus.interfaces.api.v1.schemas.mcp import MCPServerOut

router = APIRouter(tags=["mcp"])


@router.get("/mcp/servers", response_model=list[MCPServerOut])
async def list_mcp_servers(registry: MCPRegistryDep) -> list[MCPServerOut]:
    names = registry.list_servers()
    health = await registry.health_check_all()
    return [
        MCPServerOut(name=name, connected=health.get(name, False), tools=registry.list_tools(name))
        for name in names
    ]


@router.post("/mcp/servers/{server_name}/reconnect", response_model=MCPServerOut)
async def reconnect_mcp_server(server_name: str, registry: MCPRegistryDep) -> MCPServerOut:
    await registry.reconnect(server_name)
    return MCPServerOut(name=server_name, connected=True, tools=registry.list_tools(server_name))


@router.post("/mcp/servers/{server_name}/sync", response_model=MCPServerOut)
async def sync_mcp_server(server_name: str, registry: MCPRegistryDep) -> MCPServerOut:
    tools = await registry.sync_tools(server_name)
    health = await registry.health_check_all()
    return MCPServerOut(name=server_name, connected=health.get(server_name, False), tools=tools)
