from fastapi import APIRouter

from nexus.interfaces.api.v1.deps import LLMProviderDep, ProviderRegistryDep, SettingsDep
from nexus.interfaces.api.v1.schemas.providers import (
    ProvidersResponse,
    ProviderStatusOut,
    RoutingConfigOut,
)

router = APIRouter(tags=["providers"])


@router.get("/providers", response_model=ProvidersResponse)
async def get_providers(
    registry: ProviderRegistryDep, settings: SettingsDep, llm_provider: LLMProviderDep
) -> ProvidersResponse:
    statuses = [
        ProviderStatusOut(
            name=s.info.name,
            provider_type=s.info.provider_type.value,
            supported_models=s.info.supported_models,
            supports_streaming=s.info.supports_streaming,
            supports_tool_calling=s.info.supports_tool_calling,
            supports_reasoning=s.info.supports_reasoning,
            supports_embeddings=s.info.supports_embeddings,
            max_context_tokens=s.info.max_context_tokens,
            priority=s.info.priority,
            cost_tier=s.info.cost_tier.name.lower(),
            latency_tier=s.info.latency_tier.name.lower(),
            is_local=s.info.is_local,
            enabled=s.info.enabled,
            healthy=s.healthy,
            total_requests=s.metrics.total_requests,
            successful_requests=s.metrics.successful_requests,
            failed_requests=s.metrics.failed_requests,
            average_latency_seconds=s.metrics.average_latency_seconds,
            consecutive_failures=s.metrics.consecutive_failures,
        )
        for s in registry.list_statuses()
    ]

    routing = RoutingConfigOut(
        default_provider=settings.default_provider,
        routing_strategy=settings.routing_strategy,
        local_only=settings.local_only,
        allow_cloud=settings.allow_cloud,
        current_model=llm_provider.model_name,
    )

    return ProvidersResponse(providers=statuses, routing=routing)
