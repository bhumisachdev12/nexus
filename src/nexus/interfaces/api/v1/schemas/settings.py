from pydantic import BaseModel


class SettingsOut(BaseModel):
    """A curated, non-secret view of the running config — no API keys or
    connection strings. Read-only: `Settings` has no runtime-mutable store
    (it's an `lru_cache`d snapshot of env/.env at process start), so there
    is no corresponding write endpoint — see Phase 10's report for why.
    """

    app_name: str
    environment: str
    default_provider: str
    routing_strategy: str
    allow_cloud: bool
    local_only: bool
    embedding_provider: str
    embedding_model: str
    chunking_strategy: str
    chunk_size: int
    chunk_overlap: int
    job_worker_count: int
    job_default_max_retries: int
    job_retry_backoff_seconds: float
    provider_unhealthy_threshold: int
    provider_cooldown_seconds: float
