import { useQuery } from "@tanstack/react-query";

import { getJob, listJobs, type JobsQuery } from "@/lib/api/jobs";
import type { JobOut } from "@/types/job";

export const jobKeys = {
  all: ["jobs"] as const,
  list: (params: JobsQuery) => ["jobs", params] as const,
  detail: (id: string) => ["jobs", id] as const,
};

const TERMINAL_STATUSES = new Set(["completed", "failed", "cancelled"]);

function isTerminal(job: JobOut | undefined): boolean {
  return job !== undefined && TERMINAL_STATUSES.has(job.status);
}

/** Auto-refreshes every 2s — stops once every job in view has reached a
 * terminal status, so a fully-settled dashboard doesn't keep polling.
 * `refetchIntervalInBackground` is on because a real user watching a
 * long-running job (document ingestion, an agent run) routinely switches
 * tabs while it finishes — TanStack Query's default (`false`) would
 * silently stop polling the moment the tab loses focus.
 */
export function useJobs(params: JobsQuery = {}) {
  return useQuery({
    queryKey: jobKeys.list(params),
    queryFn: () => listJobs(params),
    refetchInterval: (query) => {
      const jobs = query.state.data;
      if (!jobs || jobs.some((job) => !isTerminal(job))) return 2000;
      return false;
    },
    refetchIntervalInBackground: true,
  });
}

/** Polls a single job until it reaches a terminal status — what the
 * Agent Playground and document upload progress views wait on.
 */
export function useJob(jobId: string | null) {
  return useQuery({
    queryKey: jobId ? jobKeys.detail(jobId) : ["jobs", "none"],
    queryFn: () => getJob(jobId as string),
    enabled: jobId !== null,
    refetchInterval: (query) => (isTerminal(query.state.data) ? false : 1500),
    refetchIntervalInBackground: true,
  });
}
