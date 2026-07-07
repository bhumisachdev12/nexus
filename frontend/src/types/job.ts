export type JobStatus = "pending" | "running" | "completed" | "failed" | "cancelled";

export interface JobOut {
  id: string;
  type: string;
  status: JobStatus;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  retry_count: number;
  max_retries: number;
  payload: Record<string, unknown>;
  result: Record<string, unknown> | null;
  error: string | null;
}

export interface OrchestrationTask {
  id: string;
  title: string;
  description: string;
  status: "completed" | "failed" | "skipped";
  assigned_agent: string | null;
  dependencies: string[];
  result: string | null;
  retry_count: number;
}

export interface OrchestrationTimelineEntry {
  task_id: string;
  task_title: string;
  agent_capability: string;
  success: boolean;
  attempts: number;
  tool_calls: number;
  memory_retrievals: number;
  duration_seconds: number;
  error: string | null;
}

export interface OrchestrationResult {
  objective: string;
  final_answer: string;
  completed_tasks: number;
  failed_tasks: number;
  skipped_tasks: number;
  total_duration_seconds: number;
  tasks: OrchestrationTask[];
  timeline: OrchestrationTimelineEntry[];
}

export interface DocumentIngestionResult {
  source: string;
  is_duplicate: boolean;
  total_chunks: number;
  chunks_stored: number;
  chunks_reused: number;
  chunks_removed: number;
}
