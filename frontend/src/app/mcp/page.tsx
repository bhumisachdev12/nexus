"use client";

import { Plug } from "lucide-react";
import { toast } from "sonner";

import { EmptyState } from "@/components/empty-state";
import { MCPServerCard } from "@/components/mcp/mcp-server-card";
import { PageHeader } from "@/components/page-header";
import { Skeleton } from "@/components/ui/skeleton";
import { useMcpServers, useReconnectMcpServer, useSyncMcpServer } from "@/lib/queries/mcp";

export default function McpPage() {
  const { data: servers, isLoading } = useMcpServers();
  const reconnect = useReconnectMcpServer();
  const sync = useSyncMcpServer();

  function handleReconnect(name: string) {
    reconnect.mutate(name, {
      onSuccess: () => toast.success(`Reconnected to ${name}`),
      onError: (error) => toast.error(error.message),
    });
  }

  function handleSync(name: string) {
    sync.mutate(name, {
      onSuccess: (result) => toast.success(`Synced ${result.tools.length} tool(s)`),
      onError: (error) => toast.error(error.message),
    });
  }

  return (
    <div className="flex h-full flex-col">
      <PageHeader
        title="MCP"
        description="Model Context Protocol servers connected to Nexus and the tools they expose."
      />

      <div className="flex-1 overflow-y-auto p-4">
        <div className="mx-auto flex max-w-3xl flex-col gap-3">
          {isLoading && (
            <div className="flex flex-col gap-3">
              <Skeleton className="h-24 w-full rounded-lg" />
            </div>
          )}

          {!isLoading && servers?.length === 0 && (
            <EmptyState
              icon={Plug}
              title="No MCP servers connected"
              description="Nexus doesn't connect to any MCP server by default. Register one in the backend to see it here — nothing is faked."
            />
          )}

          {servers?.map((server) => (
            <MCPServerCard
              key={server.name}
              server={server}
              onReconnect={handleReconnect}
              onSync={handleSync}
              isReconnecting={reconnect.isPending && reconnect.variables === server.name}
              isSyncing={sync.isPending && sync.variables === server.name}
            />
          ))}
        </div>
      </div>
    </div>
  );
}
