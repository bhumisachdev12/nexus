from nexus.config.settings import Settings
from nexus.core.ports.embedding_provider import EmbeddingProvider
from nexus.infrastructure.embeddings.ollama_embedding_provider import OllamaEmbeddingProvider


def build_embedding_provider(settings: Settings) -> EmbeddingProvider:
    """Select and construct the configured embedding provider.

    Deliberately independent of `llm_provider`/`build_llm_provider` — a
    deployment may reasonably pair a small local embedding model with a
    larger/remote chat model.
    """
    if settings.embedding_provider == "ollama":
        return OllamaEmbeddingProvider(
            base_url=settings.ollama_base_url, model=settings.embedding_model
        )

    raise ValueError(f"Unsupported embedding provider: {settings.embedding_provider!r}")
