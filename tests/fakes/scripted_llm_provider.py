from collections.abc import AsyncIterator

from nexus.core.entities.conversation import Message


class ScriptedLLMProvider:
    """LLMProvider stub that returns a different scripted reply on each call.

    Used to script a multi-step ReAct conversation (e.g. "decide to use a
    tool" on the first call, "give a final answer" on the second) without
    a real model.
    """

    def __init__(self, replies: list[str], model_name: str = "scripted-model") -> None:
        self._replies = list(replies)
        self.model_name = model_name
        self.received_messages: list[list[Message]] = []

    async def chat(self, messages: list[Message]) -> str:
        self.received_messages.append(messages)
        if not self._replies:
            raise AssertionError("ScriptedLLMProvider ran out of scripted replies")
        return self._replies.pop(0)

    async def stream_chat(self, messages: list[Message]) -> AsyncIterator[str]:
        reply = await self.chat(messages)
        yield reply
