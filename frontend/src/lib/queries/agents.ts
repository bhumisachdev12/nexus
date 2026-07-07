import { useMutation, useQueryClient } from "@tanstack/react-query";

import { runAgent } from "@/lib/api/agents";
import { jobKeys } from "@/lib/queries/jobs";

export function useRunAgent() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: runAgent,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: jobKeys.all });
    },
  });
}
