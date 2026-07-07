import { apiPost } from "@/lib/api/client";
import type { RunAgentResponse } from "@/types/agent";

export function runAgent(objective: string): Promise<RunAgentResponse> {
  return apiPost<RunAgentResponse>("/agents/run", { objective });
}
