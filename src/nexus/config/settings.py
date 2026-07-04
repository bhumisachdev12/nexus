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


@lru_cache
def get_settings() -> Settings:
    return Settings()
