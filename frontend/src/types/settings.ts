export interface SettingsOut {
  app_name: string;
  environment: string;
  default_provider: string;
  routing_strategy: string;
  allow_cloud: boolean;
  local_only: boolean;
  embedding_provider: string;
  embedding_model: string;
  chunking_strategy: string;
  chunk_size: number;
  chunk_overlap: number;
  job_worker_count: number;
  job_default_max_retries: number;
  job_retry_backoff_seconds: number;
  provider_unhealthy_threshold: number;
  provider_cooldown_seconds: number;
}
