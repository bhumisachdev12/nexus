import time
from collections.abc import AsyncIterator

from nexus.application.llm.provider_registry import ProviderRegistry
from nexus.application.llm.routing.base import RoutingContext, RoutingStrategy
from nexus.core.entities.conversation import Message
from nexus.core.exceptions import (
    NoAvailableProviderError,
    ProviderAuthenticationError,
    ProviderInvalidRequestError,
    ProviderModelNotFoundError,
)
from nexus.core.ports.llm_provider import ProviderHealth

_NON_RETRYABLE = (
    ProviderAuthenticationError,
    ProviderInvalidRequestError,
    ProviderModelNotFoundError,
)
"""Mirrors `BackgroundJobRunner`'s `_NON_RETRYABLE` pattern: these fail the
whole request immediately, with no attempt to fall back to another provider —
the request itself (or its credentials) is the problem, not any one provider.
"""


class LLMRouter:
    """Selects a provider per request and applies automatic fallback on
    transient failures — the single entry point application code should
    depend on instead of any concrete `LLMProvider`.

    Implements the `LLMProvider` Protocol itself (`chat`/`stream_chat`/
    `health`/`model_name`), so it's a drop-in replacement wherever a plain
    provider used to be injected (`SendMessageUseCase`, `Planner`,
    `ReActAgent`, ...) — zero changes needed in any of those call sites.
    `generate()`/`stream()` are the same operations under their more
    routing-flavored names, additionally accepting per-call `provider`/
    `model` overrides that seed `RoutingContext`.
    """

    def __init__(
        self,
        registry: ProviderRegistry,
        strategy: RoutingStrategy,
        *,
        local_only: bool = False,
        default_model: str | None = None,
    ) -> None:
        self._registry = registry
        self._strategy = strategy
        self._local_only = local_only
        self._default_model = default_model

    @property
    def model_name(self) -> str:
        candidates = self._candidates(self._default_context())
        if not candidates:
            return "router"
        info = self._registry.get_info(candidates[0])
        return info.supported_models[0] if info.supported_models else info.name

    async def chat(self, messages: list[Message]) -> str:
        return await self.generate(messages)

    async def stream_chat(self, messages: list[Message]) -> AsyncIterator[str]:
        async for chunk in self.stream(messages):
            yield chunk

    async def health(self) -> ProviderHealth:
        statuses = self._registry.list_statuses()
        healthy_names = [s.info.name for s in statuses if s.info.enabled and s.healthy]
        if healthy_names:
            return ProviderHealth(available=True, detail=f"Healthy providers: {healthy_names}")
        return ProviderHealth(available=False, detail="No healthy providers registered")

    async def generate(
        self, messages: list[Message], *, provider: str | None = None, model: str | None = None
    ) -> str:
        context = self._context(provider, model)
        errors: list[str] = []
        for name in self._candidates(context):
            adapter = self._registry.get(name)
            start = time.monotonic()
            try:
                result = await adapter.chat(messages)
            except _NON_RETRYABLE:
                self._registry.record_failure(name)
                raise
            except Exception as exc:  # noqa: BLE001 — classified as retryable, try next candidate
                self._registry.record_failure(name)
                errors.append(f"{name}: {exc}")
                continue
            self._registry.record_success(name, time.monotonic() - start)
            return result
        raise NoAvailableProviderError(_no_provider_message(errors))

    async def stream(
        self, messages: list[Message], *, provider: str | None = None, model: str | None = None
    ) -> AsyncIterator[str]:
        context = self._context(provider, model)
        errors: list[str] = []
        for name in self._candidates(context):
            adapter = self._registry.get(name)
            start = time.monotonic()
            started = False
            try:
                async for chunk in adapter.stream_chat(messages):
                    started = True
                    yield chunk
            except _NON_RETRYABLE:
                self._registry.record_failure(name)
                raise
            except Exception as exc:  # noqa: BLE001
                self._registry.record_failure(name)
                if started:
                    # Already streamed partial content to the caller — switching
                    # providers now would silently corrupt the reply, so this
                    # failure must surface rather than be retried.
                    raise
                errors.append(f"{name}: {exc}")
                continue
            self._registry.record_success(name, time.monotonic() - start)
            return
        raise NoAvailableProviderError(_no_provider_message(errors))

    def _context(self, provider: str | None, model: str | None) -> RoutingContext:
        return RoutingContext(
            preferred_provider=provider,
            preferred_model=model or self._default_model,
        )

    def _default_context(self) -> RoutingContext:
        return RoutingContext(preferred_model=self._default_model)

    def _candidates(self, context: RoutingContext) -> list[str]:
        statuses = [s for s in self._registry.list_statuses() if s.info.enabled and s.healthy]
        if self._local_only:
            statuses = [s for s in statuses if s.info.is_local]
        return self._strategy.select(statuses, context)


def _no_provider_message(errors: list[str]) -> str:
    if errors:
        return "All providers failed: " + "; ".join(errors)
    return "No provider available for this request"
