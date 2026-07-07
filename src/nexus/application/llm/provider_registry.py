from nexus.application.llm.health_monitor import ProviderHealthMonitor
from nexus.core.entities.provider import ProviderInfo, ProviderStatus
from nexus.core.exceptions import ProviderNotFoundError
from nexus.core.ports.llm_provider import LLMProvider


class ProviderRegistry:
    """Registration, lookup, and health-status exposure for `LLMProvider` adapters.

    Holds only `LLMProvider` port instances plus their `ProviderInfo`
    metadata — it never imports or branches on a concrete provider class
    (Ollama, OpenAI, ...), mirroring `ToolRegistry`'s relationship to `Tool`.
    Health tracking is delegated to a composed `ProviderHealthMonitor`
    rather than duplicated here, so "expose health status" and "track
    metrics" stay one implementation, consulted through one facade.
    """

    def __init__(self, health_monitor: ProviderHealthMonitor | None = None) -> None:
        self._providers: dict[str, LLMProvider] = {}
        self._info: dict[str, ProviderInfo] = {}
        self._health_monitor = health_monitor or ProviderHealthMonitor()

    def register(self, provider: LLMProvider, info: ProviderInfo) -> None:
        self._providers[info.name] = provider
        self._info[info.name] = info

    def unregister(self, name: str) -> None:
        self._providers.pop(name, None)
        self._info.pop(name, None)

    def get(self, name: str) -> LLMProvider:
        try:
            return self._providers[name]
        except KeyError:
            raise ProviderNotFoundError(name) from None

    def get_info(self, name: str) -> ProviderInfo:
        try:
            return self._info[name]
        except KeyError:
            raise ProviderNotFoundError(name) from None

    def list_providers(self) -> list[ProviderInfo]:
        return list(self._info.values())

    def list_statuses(self) -> list[ProviderStatus]:
        return [
            ProviderStatus(
                info=info,
                metrics=self._health_monitor.get_metrics(name),
                healthy=self._health_monitor.is_healthy(name),
            )
            for name, info in self._info.items()
        ]

    def is_healthy(self, name: str) -> bool:
        return self._health_monitor.is_healthy(name)

    def record_success(self, name: str, latency_seconds: float) -> None:
        self._health_monitor.record_success(name, latency_seconds)

    def record_failure(self, name: str) -> None:
        self._health_monitor.record_failure(name)
