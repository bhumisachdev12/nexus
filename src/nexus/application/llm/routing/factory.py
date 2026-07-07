from nexus.application.llm.routing.base import RoutingStrategy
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
from nexus.config.settings import Settings

_STRATEGIES_WITHOUT_CONFIG = {
    "explicit_provider": ExplicitProviderStrategy,
    "explicit_model": ExplicitModelStrategy,
    "lowest_latency": LowestLatencyStrategy,
    "lowest_cost": LowestCostStrategy,
    "highest_capability": HighestCapabilityStrategy,
    "local_only": LocalOnlyStrategy,
    "cloud_only": CloudOnlyStrategy,
    "priority_order": PriorityOrderStrategy,
}


def build_routing_strategy(settings: Settings) -> RoutingStrategy:
    """The only place that branches on `settings.routing_strategy` — adding a
    new strategy means adding one class plus one branch here, mirroring
    `infrastructure/llm/provider_factory.build_provider_registry`'s
    relationship to concrete provider adapters.
    """
    name = settings.routing_strategy
    if name == "default_provider":
        return DefaultProviderStrategy(settings.default_provider)
    if name == "fallback_chain":
        return FallbackChainStrategy(settings.parsed_fallback_chain())
    strategy_cls = _STRATEGIES_WITHOUT_CONFIG.get(name)
    if strategy_cls is not None:
        return strategy_cls()
    raise ValueError(f"Unknown routing strategy: {name!r}")
