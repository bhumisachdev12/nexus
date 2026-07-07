import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { listMcpServers, reconnectMcpServer, syncMcpServer } from "@/lib/api/mcp";

export const mcpKeys = {
  servers: ["mcp", "servers"] as const,
};

export function useMcpServers() {
  return useQuery({
    queryKey: mcpKeys.servers,
    queryFn: listMcpServers,
    refetchInterval: 10000,
    refetchIntervalInBackground: true,
  });
}

export function useReconnectMcpServer() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: reconnectMcpServer,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: mcpKeys.servers });
    },
  });
}

export function useSyncMcpServer() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: syncMcpServer,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: mcpKeys.servers });
    },
  });
}
