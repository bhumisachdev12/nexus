from collections.abc import AsyncIterator
from typing import Protocol

from nexus.core.entities.conversation import Message


class LLMProvider(Protocol):
    """A chat-capable language model, independent of any specific vendor.

    Application code depends only on this Protocol, never on a concrete
    provider (Ollama, OpenAI, Anthropic, ...) — swapping providers is a
    matter of wiring a different adapter in the container, not touching
    use cases.
    """

    async def chat(self, messages: list[Message]) -> str:
        """Return the full assistant reply for the given message history."""
        ...

    def stream_chat(self, messages: list[Message]) -> AsyncIterator[str]:
        """Yield the assistant reply incrementally, chunk by chunk."""
        ...
