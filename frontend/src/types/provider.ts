export interface ProviderStatusOut {
  name: string;
  provider_type: string;
  supported_models: string[];
  supports_streaming: boolean;
  supports_tool_calling: boolean;
  supports_reasoning: boolean;
  supports_embeddings: boolean;
  max_context_tokens: number;
  priority: number;
  cost_tier: string;
  latency_tier: string;
  is_local: boolean;
  enabled: boolean;
  healthy: boolean;
  total_requests: number;
  successful_requests: number;
  failed_requests: number;
  average_latency_seconds: number;
  consecutive_failures: number;
}

export interface RoutingConfigOut {
  default_provider: string;
  routing_strategy: string;
  local_only: boolean;
  allow_cloud: boolean;
  current_model: string;
}

export interface ProvidersResponse {
  providers: ProviderStatusOut[];
  routing: RoutingConfigOut;
}
