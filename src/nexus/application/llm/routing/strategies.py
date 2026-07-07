from nexus.application.llm.routing.base import RoutingContext, _by_priority
from nexus.core.entities.provider import ProviderStatus


class DefaultProviderStrategy:
    """Steady-state config: try the configured default first, then everything
    else by priority as automatic fallback.
    """

    def __init__(self, default_provider: str) -> None:
        self._default_provider = default_provider

    def select(self, statuses: list[ProviderStatus], _context: RoutingContext) -> list[str]:
        ordered = _by_priority(statuses)
        names = [s.info.name for s in ordered]
        if self._default_provider in names:
            names.remove(self._default_provider)
            return [self._default_provider, *names]
        return names


class ExplicitProviderStrategy:
    """A caller-specified provider override (`RoutingContext.preferred_provider`).

    Deliberately strict — no fallback is appended. If the caller asked for
    a specific provider by name, silently rerouting to a different one
    would violate their explicit choice.
    """

    def select(self, statuses: list[ProviderStatus], context: RoutingContext) -> list[str]:
        if context.preferred_provider is None:
            return []
        names = {s.info.name for s in statuses}
        return [context.preferred_provider] if context.preferred_provider in names else []


class ExplicitModelStrategy:
    """A caller-specified model override (`RoutingContext.preferred_model`).

    Same strictness as `ExplicitProviderStrategy`: only providers that
    actually advertise the requested model are candidates — no substituting
    a different model just because its provider is otherwise healthy.
    """

    def select(self, statuses: list[ProviderStatus], context: RoutingContext) -> list[str]:
        if context.preferred_model is None:
            return []
        matching = [s for s in statuses if context.preferred_model in s.info.supported_models]
        return [s.info.name for s in _by_priority(matching)]


class PriorityOrderStrategy:
    """Every available provider, ordered purely by configured `priority`."""

    def select(self, statuses: list[ProviderStatus], _context: RoutingContext) -> list[str]:
        return [s.info.name for s in _by_priority(statuses)]


class FallbackChainStrategy:
    """An explicit, operator-configured provider order (`settings.fallback_chain`).

    Unlike every other strategy, the order here comes from configuration
    text, not computed metadata — providers not present in the configured
    chain are never candidates, regardless of health or priority.
    """

    def __init__(self, chain: list[str]) -> None:
        self._chain = chain

    def select(self, statuses: list[ProviderStatus], _context: RoutingContext) -> list[str]:
        available = {s.info.name for s in statuses}
        return [name for name in self._chain if name in available]


class LowestLatencyStrategy:
    """Fastest providers first: `latency_tier`, then measured average latency."""

    def select(self, statuses: list[ProviderStatus], _context: RoutingContext) -> list[str]:
        ordered = sorted(
            statuses,
            key=lambda s: (
                s.info.latency_tier,
                s.metrics.average_latency_seconds,
                s.info.priority,
                s.info.name,
            ),
        )
        return [s.info.name for s in ordered]


class LowestCostStrategy:
    """Cheapest providers first: `cost_tier`, then priority as a tiebreak."""

    def select(self, statuses: list[ProviderStatus], _context: RoutingContext) -> list[str]:
        ordered = sorted(
            statuses, key=lambda s: (s.info.cost_tier, s.info.priority, s.info.name)
        )
        return [s.info.name for s in ordered]


class HighestCapabilityStrategy:
    """Most capable providers first: count of supported capability flags,
    then max context window, then priority as tiebreaks.
    """

    def select(self, statuses: list[ProviderStatus], _context: RoutingContext) -> list[str]:
        def capability_score(status: ProviderStatus) -> int:
            info = status.info
            return sum(
                (
                    info.supports_tool_calling,
                    info.supports_reasoning,
                    info.supports_embeddings,
                    info.supports_streaming,
                )
            )

        ordered = sorted(
            statuses,
            key=lambda s: (
                -capability_score(s),
                -s.info.max_context_tokens,
                s.info.priority,
                s.info.name,
            ),
        )
        return [s.info.name for s in ordered]


class LocalOnlyStrategy:
    """Only providers running locally (`ProviderInfo.is_local`), by priority."""

    def select(self, statuses: list[ProviderStatus], _context: RoutingContext) -> list[str]:
        local = [s for s in statuses if s.info.is_local]
        return [s.info.name for s in _by_priority(local)]


class CloudOnlyStrategy:
    """Only cloud providers (`not ProviderInfo.is_local`), by priority."""

    def select(self, statuses: list[ProviderStatus], _context: RoutingContext) -> list[str]:
        cloud = [s for s in statuses if not s.info.is_local]
        return [s.info.name for s in _by_priority(cloud)]
