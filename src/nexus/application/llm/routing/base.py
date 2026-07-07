from dataclasses import dataclass
from typing import Protocol

from nexus.core.entities.provider import ProviderStatus


@dataclass
class RoutingContext:
    """Per-request routing hints — set from `LLMRouter.generate()`/`stream()`
    call-site overrides, not from global settings. A strategy that doesn't
    care about explicit overrides (e.g. `PriorityOrderStrategy`) simply
    ignores this.
    """

    preferred_provider: str | None = None
    preferred_model: str | None = None


class RoutingStrategy(Protocol):
    """Picks and orders candidate providers for one request.

    `select()` receives only *already enabled-and-healthy* statuses (the
    router filters those out before calling in) and returns an ordered
    list of provider names, best choice first. The router then walks that
    list, trying each until one succeeds — so returning more than one name
    is what gives a strategy "automatic fallback within its own criteria"
    for free, with no extra fallback logic of its own.
    """

    def select(self, statuses: list[ProviderStatus], context: RoutingContext) -> list[str]: ...


def _by_priority(statuses: list[ProviderStatus]) -> list[ProviderStatus]:
    """Shared tiebreak: ascending priority (lower runs first), then name for determinism."""
    return sorted(statuses, key=lambda s: (s.info.priority, s.info.name))
