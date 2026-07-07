import { apiGet, apiPost } from "@/lib/api/client";
import type { MCPServerOut } from "@/types/mcp";

export function listMcpServers(): Promise<MCPServerOut[]> {
  return apiGet<MCPServerOut[]>("/mcp/servers");
}

export function reconnectMcpServer(name: string): Promise<MCPServerOut> {
  return apiPost<MCPServerOut>(`/mcp/servers/${encodeURIComponent(name)}/reconnect`);
}

export function syncMcpServer(name: string): Promise<MCPServerOut> {
  return apiPost<MCPServerOut>(`/mcp/servers/${encodeURIComponent(name)}/sync`);
}
