import { useQuery } from "@tanstack/react-query";

import { getProviders } from "@/lib/api/providers";

export const providerKeys = {
  all: ["providers"] as const,
};

export function useProviders() {
  return useQuery({
    queryKey: providerKeys.all,
    queryFn: getProviders,
    refetchInterval: 10000,
    refetchIntervalInBackground: true,
  });
}
