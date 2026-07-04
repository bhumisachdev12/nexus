from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Protocol

from nexus.core.entities.conversation import Message


@dataclass
class ProviderHealth:
    """Point-in-time availability of an LLM provider, for future dashboards/monitoring."""

    available: bool
    detail: str | None = None


class LLMProvider(Protocol):
    """A chat-capable language model, independent of any specific vendor.

    Application code depends only on this Protocol, never on a concrete
    provider (Ollama, OpenAI, Anthropic, ...) — swapping providers is a
    matter of wiring a different adapter in the container, not touching
    use cases.
    """

    model_name: str

    async def chat(self, messages: list[Message]) -> str:
        """Return the full assistant reply for the given message history."""
        ...

    def stream_chat(self, messages: list[Message]) -> AsyncIterator[str]:
        """Yield the assistant reply incrementally, chunk by chunk."""
        ...

    async def health(self) -> ProviderHealth:
        """Report whether the provider is currently reachable."""
        ...
