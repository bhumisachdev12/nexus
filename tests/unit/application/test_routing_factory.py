import pytest

from nexus.application.llm.routing.factory import build_routing_strategy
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

_STRATEGY_CLASSES = {
    "explicit_provider": ExplicitProviderStrategy,
    "explicit_model": ExplicitModelStrategy,
    "lowest_latency": LowestLatencyStrategy,
    "lowest_cost": LowestCostStrategy,
    "highest_capability": HighestCapabilityStrategy,
    "local_only": LocalOnlyStrategy,
    "cloud_only": CloudOnlyStrategy,
    "priority_order": PriorityOrderStrategy,
}


@pytest.mark.parametrize("name,expected_cls", _STRATEGY_CLASSES.items())
def test_builds_the_expected_strategy_class(name: str, expected_cls: type) -> None:
    settings = Settings(routing_strategy=name)

    strategy = build_routing_strategy(settings)

    assert isinstance(strategy, expected_cls)


def test_default_provider_strategy_uses_the_configured_default() -> None:
    settings = Settings(routing_strategy="default_provider", default_provider="openai")

    strategy = build_routing_strategy(settings)

    assert isinstance(strategy, DefaultProviderStrategy)
    assert strategy._default_provider == "openai"


def test_fallback_chain_strategy_uses_the_parsed_chain() -> None:
    settings = Settings(routing_strategy="fallback_chain", fallback_chain="ollama, openai")

    strategy = build_routing_strategy(settings)

    assert isinstance(strategy, FallbackChainStrategy)
    assert strategy._chain == ["ollama", "openai"]


def test_unknown_strategy_name_raises() -> None:
    settings = Settings(routing_strategy="not-a-real-strategy")

    with pytest.raises(ValueError, match="not-a-real-strategy"):
        build_routing_strategy(settings)
