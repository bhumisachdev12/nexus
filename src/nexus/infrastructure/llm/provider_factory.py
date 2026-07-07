from nexus.application.llm.provider_registry import ProviderRegistry
from nexus.config.settings import Settings
from nexus.core.entities.provider import CostTier, LatencyTier, ProviderInfo, ProviderType
from nexus.infrastructure.llm.anthropic_provider import AnthropicProvider
from nexus.infrastructure.llm.ollama_provider import OllamaProvider
from nexus.infrastructure.llm.openai_provider import OpenAIProvider


def build_provider_registry(settings: Settings) -> ProviderRegistry:
    """Register every configured provider — the only place that constructs
    concrete provider adapters. Ollama is always registered (it's local,
    needs no credentials); OpenAI/Anthropic register only when their API
    key is configured, so a zero-config setup still works with just Ollama.

    Adding a future provider (Gemini, Groq, OpenRouter, ...) means writing
    one adapter class plus one `if` branch here — nothing else changes.
    """
    registry = ProviderRegistry()

    registry.register(
        OllamaProvider(base_url=settings.ollama_base_url, model=settings.ollama_model),
        ProviderInfo(
            name="ollama",
            provider_type=ProviderType.OLLAMA,
            supported_models=[settings.ollama_model],
            supports_streaming=True,
            supports_tool_calling=False,
            supports_reasoning=False,
            supports_embeddings=False,
            max_context_tokens=8192,
            priority=10,
            cost_tier=CostTier.FREE,
            latency_tier=LatencyTier.LOW,
            is_local=True,
        ),
    )

    if settings.openai_api_key:
        registry.register(
            OpenAIProvider(
                api_key=settings.openai_api_key,
                model=settings.openai_model,
                base_url=settings.openai_base_url,
            ),
            ProviderInfo(
                name="openai",
                provider_type=ProviderType.OPENAI,
                supported_models=list({settings.openai_model, "gpt-4o", "gpt-4o-mini"}),
                supports_streaming=True,
                supports_tool_calling=True,
                supports_reasoning=True,
                supports_embeddings=True,
                max_context_tokens=128_000,
                priority=50,
                cost_tier=CostTier.MEDIUM,
                latency_tier=LatencyTier.MEDIUM,
                is_local=False,
            ),
        )

    if settings.anthropic_api_key:
        registry.register(
            AnthropicProvider(
                api_key=settings.anthropic_api_key,
                model=settings.anthropic_model,
                base_url=settings.anthropic_base_url,
            ),
            ProviderInfo(
                name="anthropic",
                provider_type=ProviderType.ANTHROPIC,
                supported_models=list(
                    {settings.anthropic_model, "claude-3-5-sonnet-20241022"}
                ),
                supports_streaming=True,
                supports_tool_calling=True,
                supports_reasoning=True,
                supports_embeddings=False,
                max_context_tokens=200_000,
                priority=60,
                cost_tier=CostTier.MEDIUM,
                latency_tier=LatencyTier.MEDIUM,
                is_local=False,
            ),
        )

    return registry
