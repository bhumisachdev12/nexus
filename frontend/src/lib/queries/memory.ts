import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { browseOrSearchMemory, deleteMemory, type MemoryQuery } from "@/lib/api/memory";

export const memoryKeys = {
  all: ["memory"] as const,
  list: (params: MemoryQuery) => ["memory", params] as const,
};

export function useMemory(params: MemoryQuery) {
  return useQuery({
    queryKey: memoryKeys.list(params),
    queryFn: () => browseOrSearchMemory(params),
  });
}

export function useDeleteMemory() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: deleteMemory,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: memoryKeys.all });
    },
  });
}
