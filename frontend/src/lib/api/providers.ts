import { apiGet } from "@/lib/api/client";
import type { ProvidersResponse } from "@/types/provider";

export function getProviders(): Promise<ProvidersResponse> {
  return apiGet<ProvidersResponse>("/providers");
}
