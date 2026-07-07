import asyncio
from uuid import UUID

from nexus.core.entities.agent import AgentResult, ReasoningStep


class FakeSpecializedAgent:
    """SpecializedAgent test double: scripted result(s), optional transient failures."""

    def __init__(
        self,
        capability: str,
        *,
        final_answer: str = "done",
        tool_call_count: int = 0,
        fail_times: int = 0,
        raise_times: int = 0,
        sleep_seconds: float = 0.0,
    ) -> None:
        self.capability = capability
        self._final_answer = final_answer
        self._tool_call_count = tool_call_count
        self._fail_times = fail_times
        self._raise_times = raise_times
        self._sleep_seconds = sleep_seconds
        self.call_count = 0
        self.received_prompts: list[str] = []

    async def run(self, prompt: str, *, conversation_id: UUID | None = None) -> AgentResult:
        self.call_count += 1
        self.received_prompts.append(prompt)

        if self._sleep_seconds:
            await asyncio.sleep(self._sleep_seconds)

        if self.call_count <= self._raise_times:
            raise RuntimeError("simulated agent crash")

        steps = [
            ReasoningStep(thought="working", tool_name="fake_tool")
            for _ in range(self._tool_call_count)
        ]

        if self.call_count <= self._fail_times:
            return AgentResult(
                success=False,
                final_answer=None,
                reasoning_steps=steps,
                iterations=1,
                error="simulated agent failure",
            )

        return AgentResult(
            success=True, final_answer=self._final_answer, reasoning_steps=steps, iterations=1
        )
