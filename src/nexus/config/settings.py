from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration, sourced from environment variables / .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    app_name: str = "nexus"
    environment: str = "development"
    debug: bool = True
    log_level: str = "INFO"

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # LLM
    llm_provider: str = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"

    # LLM routing — see application/llm/router.py. `llm_provider` above is kept
    # (unchanged) for backward compatibility; `default_provider` is the routing
    # layer's equivalent, read by `DefaultProviderStrategy`/`ExplicitModelStrategy`.
    default_provider: str = "ollama"
    default_model: str = ""
    """Fallback value for `RoutingContext.preferred_model` when a call site
    doesn't override it — what `ExplicitModelStrategy` matches against absent
    a per-call model."""
    routing_strategy: str = "default_provider"
    allow_cloud: bool = True
    local_only: bool = False
    fallback_chain: str = ""
    """Comma-separated provider names, e.g. "ollama,openai". Used by
    `FallbackChainStrategy`. If empty, falls back to `primary_provider`/
    `secondary_provider` — see `parsed_fallback_chain()`."""
    primary_provider: str = ""
    secondary_provider: str = ""
    provider_unhealthy_threshold: int = 3
    provider_cooldown_seconds: float = 30.0

    # LLM providers — optional cloud adapters, registered only when their API
    # key is configured (see infrastructure/llm/provider_factory.py).
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    anthropic_api_key: str = ""
    anthropic_base_url: str = "https://api.anthropic.com/v1"
    anthropic_model: str = "claude-3-5-sonnet-20241022"

    # Persistence
    database_url: str = "sqlite+aiosqlite:///./nexus.db"

    # Vector store
    chroma_persist_dir: str = "./chroma_db"
    chroma_collection_name: str = "nexus_memory"

    # Embeddings — independent of `llm_provider` so a small local embedding
    # model can be paired with a larger/remote chat model.
    embedding_provider: str = "ollama"
    embedding_model: str = "nomic-embed-text"

    # Prompts (wired up starting Phase 1)
    prompts_dir: str = "./prompts"

    # Tools — sandbox root the filesystem_read tool is confined to.
    filesystem_tool_root: str = "./workspace"

    # Document ingestion
    chunking_strategy: str = "recursive"
    chunk_size: int = 1000
    chunk_overlap: int = 100
    document_upload_dir: str = "./uploads"
    """Where the documents API (Phase 10) writes uploaded files before
    handing their path to `DocumentIngestionService` via a background job."""

    # Background jobs
    job_worker_count: int = 2
    job_queue_max_size: int = 0
    """0 = unbounded, matching asyncio.Queue's own convention."""
    job_default_max_retries: int = 2
    job_retry_backoff_seconds: float = 0.5

    def parsed_fallback_chain(self) -> list[str]:
        """`fallback_chain` if set, else `[primary_provider, secondary_provider]`
        (skipping unset ones) — lets a simple two-tier setup skip the comma syntax.
        """
        if self.fallback_chain:
            return [name.strip() for name in self.fallback_chain.split(",") if name.strip()]
        return [p for p in (self.primary_provider, self.secondary_provider) if p]


@lru_cache
def get_settings() -> Settings:
    return Settings()
