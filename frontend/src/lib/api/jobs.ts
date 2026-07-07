import { apiGet } from "@/lib/api/client";
import type { JobOut, JobStatus } from "@/types/job";

export interface JobsQuery {
  status?: JobStatus;
  job_type?: string;
  limit?: number;
  offset?: number;
  [key: string]: string | number | boolean | undefined | null;
}

export function listJobs(params: JobsQuery = {}): Promise<JobOut[]> {
  return apiGet<JobOut[]>("/jobs", params);
}

export function getJob(jobId: string): Promise<JobOut> {
  return apiGet<JobOut>(`/jobs/${jobId}`);
}
