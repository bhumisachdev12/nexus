from pydantic import BaseModel


class ProviderStatusOut(BaseModel):
    name: str
    provider_type: str
    supported_models: list[str]
    supports_streaming: bool
    supports_tool_calling: bool
    supports_reasoning: bool
    supports_embeddings: bool
    max_context_tokens: int
    priority: int
    cost_tier: str
    latency_tier: str
    is_local: bool
    enabled: bool
    healthy: bool
    total_requests: int
    successful_requests: int
    failed_requests: int
    average_latency_seconds: float
    consecutive_failures: int


class RoutingConfigOut(BaseModel):
    default_provider: str
    routing_strategy: str
    local_only: bool
    allow_cloud: bool
    current_model: str


class ProvidersResponse(BaseModel):
    providers: list[ProviderStatusOut]
    routing: RoutingConfigOut
