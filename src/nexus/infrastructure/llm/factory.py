from nexus.config.settings import Settings
from nexus.core.ports.llm_provider import LLMProvider
from nexus.infrastructure.llm.ollama_provider import OllamaProvider


def build_llm_provider(settings: Settings) -> LLMProvider:
    """Select and construct the configured LLM provider.

    The only place in the codebase that branches on `settings.llm_provider`
    — adding a second provider later (OpenAI, Anthropic) means adding a
    branch here, not touching application code.
    """
    if settings.llm_provider == "ollama":
        return OllamaProvider(base_url=settings.ollama_base_url, model=settings.ollama_model)

    raise ValueError(f"Unsupported LLM provider: {settings.llm_provider!r}")
