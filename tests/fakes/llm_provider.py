from collections.abc import AsyncIterator

from nexus.core.entities.conversation import Message
from nexus.core.ports.llm_provider import ProviderHealth


class FakeLLMProvider:
    """LLMProvider stub that records what it was called with and returns a fixed reply."""

    def __init__(
        self,
        reply: str = "fake reply",
        fail_with: Exception | None = None,
        model_name: str = "fake-model",
        health: ProviderHealth | None = None,
    ) -> None:
        self.reply = reply
        self.fail_with = fail_with
        self.model_name = model_name
        self._health = health or ProviderHealth(available=True)
        self.received_messages: list[list[Message]] = []

    async def chat(self, messages: list[Message]) -> str:
        self.received_messages.append(messages)
        if self.fail_with is not None:
            raise self.fail_with
        return self.reply

    async def stream_chat(self, messages: list[Message]) -> AsyncIterator[str]:
        self.received_messages.append(messages)
        if self.fail_with is not None:
            raise self.fail_with
        for word in self.reply.split(" "):
            yield word + " "

    async def health(self) -> ProviderHealth:
        return self._health
