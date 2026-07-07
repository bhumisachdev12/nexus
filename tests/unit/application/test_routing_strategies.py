from nexus.application.llm.routing.base import RoutingContext
from nexus.application.llm.routing.strategies import (
    CloudOnlyStrategy,
    DefaultProviderStrategy,
    ExplicitModelStrategy,
    ExplicitProviderStrategy,
    FallbackChainStrategy,
    HighestCapabilityStrategy,
    LocalOnlyStrategy,
    LowestCostStrategy,
    LowestLatencyStrategy,
    PriorityOrderStrategy,
)
from nexus.core.entities.provider import (
    CostTier,
    LatencyTier,
    ProviderInfo,
    ProviderMetrics,
    ProviderStatus,
    ProviderType,
)

_NO_CONTEXT = RoutingContext()


def _status(name: str, **overrides) -> ProviderStatus:
    defaults: dict = {"name": name, "provider_type": ProviderType.OLLAMA}
    defaults.update(overrides)
    metrics = defaults.pop("metrics", ProviderMetrics())
    return ProviderStatus(info=ProviderInfo(**defaults), metrics=metrics, healthy=True)


def test_default_provider_strategy_puts_default_first_then_rest_by_priority() -> None:
    statuses = [
        _status("ollama", priority=10),
        _status("openai", priority=5),
        _status("anthropic", priority=1),
    ]
    strategy = DefaultProviderStrategy("ollama")

    result = strategy.select(statuses, _NO_CONTEXT)

    assert result == ["ollama", "anthropic", "openai"]


def test_default_provider_strategy_falls_back_to_priority_order_if_default_missing() -> None:
    statuses = [_status("openai", priority=5), _status("anthropic", priority=1)]
    strategy = DefaultProviderStrategy("ollama")

    result = strategy.select(statuses, _NO_CONTEXT)

    assert result == ["anthropic", "openai"]


def test_explicit_provider_strategy_returns_only_the_preferred_provider() -> None:
    statuses = [_status("ollama"), _status("openai")]
    strategy = ExplicitProviderStrategy()

    result = strategy.select(statuses, RoutingContext(preferred_provider="openai"))

    assert result == ["openai"]


def test_explicit_provider_strategy_returns_empty_without_a_preference() -> None:
    statuses = [_status("ollama")]
    strategy = ExplicitProviderStrategy()

    assert strategy.select(statuses, _NO_CONTEXT) == []


def test_explicit_provider_strategy_returns_empty_when_preferred_is_unavailable() -> None:
    statuses = [_status("ollama")]
    strategy = ExplicitProviderStrategy()

    result = strategy.select(statuses, RoutingContext(preferred_provider="openai"))

    assert result == []


def test_explicit_model_strategy_matches_only_providers_supporting_the_model() -> None:
    statuses = [
        _status("ollama", supported_models=["llama3.2"], priority=10),
        _status("openai", supported_models=["gpt-4o"], priority=5),
        _status("openrouter", supported_models=["gpt-4o", "llama3.2"], priority=1),
    ]
    strategy = ExplicitModelStrategy()

    result = strategy.select(statuses, RoutingContext(preferred_model="gpt-4o"))

    assert result == ["openrouter", "openai"]


def test_explicit_model_strategy_returns_empty_without_a_preference() -> None:
    statuses = [_status("ollama", supported_models=["llama3.2"])]
    strategy = ExplicitModelStrategy()

    assert strategy.select(statuses, _NO_CONTEXT) == []


def test_priority_order_strategy_sorts_ascending_with_name_tiebreak() -> None:
    statuses = [
        _status("b", priority=5),
        _status("a", priority=5),
        _status("c", priority=1),
    ]
    strategy = PriorityOrderStrategy()

    assert strategy.select(statuses, _NO_CONTEXT) == ["c", "a", "b"]


def test_fallback_chain_strategy_follows_configured_order_not_priority() -> None:
    statuses = [
        _status("ollama", priority=1),
        _status("openai", priority=100),
        _status("anthropic", priority=50),
    ]
    strategy = FallbackChainStrategy(["openai", "ollama"])

    result = strategy.select(statuses, _NO_CONTEXT)

    assert result == ["openai", "ollama"]


def test_fallback_chain_strategy_drops_unavailable_entries() -> None:
    statuses = [_status("ollama")]
    strategy = FallbackChainStrategy(["openai", "ollama", "anthropic"])

    assert strategy.select(statuses, _NO_CONTEXT) == ["ollama"]


def test_lowest_latency_strategy_orders_by_latency_tier_then_measured_latency() -> None:
    fast_metrics = ProviderMetrics(successful_requests=1, total_latency_seconds=0.1)
    slow_metrics = ProviderMetrics(successful_requests=1, total_latency_seconds=0.9)
    statuses = [
        _status("slow-local", latency_tier=LatencyTier.LOW, metrics=slow_metrics),
        _status("fast-local", latency_tier=LatencyTier.LOW, metrics=fast_metrics),
        _status("cloud", latency_tier=LatencyTier.HIGH),
    ]
    strategy = LowestLatencyStrategy()

    result = strategy.select(statuses, _NO_CONTEXT)

    assert result == ["fast-local", "slow-local", "cloud"]


def test_lowest_cost_strategy_orders_by_cost_tier() -> None:
    statuses = [
        _status("openai", cost_tier=CostTier.HIGH),
        _status("ollama", cost_tier=CostTier.FREE),
        _status("anthropic", cost_tier=CostTier.MEDIUM),
    ]
    strategy = LowestCostStrategy()

    assert strategy.select(statuses, _NO_CONTEXT) == ["ollama", "anthropic", "openai"]


def test_highest_capability_strategy_orders_by_capability_flag_count() -> None:
    statuses = [
        _status("ollama", supports_tool_calling=False, supports_reasoning=False),
        _status(
            "openai",
            supports_tool_calling=True,
            supports_reasoning=True,
            supports_embeddings=True,
        ),
    ]
    strategy = HighestCapabilityStrategy()

    assert strategy.select(statuses, _NO_CONTEXT) == ["openai", "ollama"]


def test_highest_capability_strategy_breaks_ties_with_max_context_tokens() -> None:
    statuses = [
        _status("small", max_context_tokens=4096),
        _status("large", max_context_tokens=128_000),
    ]
    strategy = HighestCapabilityStrategy()

    assert strategy.select(statuses, _NO_CONTEXT) == ["large", "small"]


def test_local_only_strategy_filters_to_local_providers() -> None:
    statuses = [
        _status("ollama", is_local=True),
        _status("openai", is_local=False),
    ]
    strategy = LocalOnlyStrategy()

    assert strategy.select(statuses, _NO_CONTEXT) == ["ollama"]


def test_cloud_only_strategy_filters_to_cloud_providers() -> None:
    statuses = [
        _status("ollama", is_local=True),
        _status("openai", is_local=False),
        _status("anthropic", is_local=False),
    ]
    strategy = CloudOnlyStrategy()

    assert set(strategy.select(statuses, _NO_CONTEXT)) == {"openai", "anthropic"}
