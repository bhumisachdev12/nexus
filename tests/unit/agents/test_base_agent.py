import asyncio

import pytest

from nexus.agents.base_agent import BaseAgent


class _FakeGraph:
    def __init__(self, result=None, sleep_seconds: float = 0.0, raise_exc: Exception | None = None):
        self._result = result
        self._sleep_seconds = sleep_seconds
        self._raise_exc = raise_exc

    async def ainvoke(self, state):
        if self._sleep_seconds:
            await asyncio.sleep(self._sleep_seconds)
        if self._raise_exc is not None:
            raise self._raise_exc
        return self._result


def _initial_state(**overrides):
    base = {
        "task": "task",
        "conversation_id": None,
        "conversation": [],
        "working_memory": [],
        "retrieved_memories": [],
        "tool_history": [],
        "observations": [],
        "reasoning_steps": [],
        "iteration_count": 0,
        "max_iterations": 5,
        "final_answer": None,
    }
    base.update(overrides)
    return base


@pytest.mark.asyncio
async def test_run_extracts_result_from_final_state() -> None:
    final_state = _initial_state(final_answer="42", iteration_count=2, reasoning_steps=["a", "b"])
    agent = BaseAgent(_FakeGraph(result=final_state))

    result = await agent.run(_initial_state())

    assert result.success is True
    assert result.final_answer == "42"
    assert result.iterations == 2
    assert result.reasoning_steps == ["a", "b"]


@pytest.mark.asyncio
async def test_run_times_out_and_reports_failure() -> None:
    agent = BaseAgent(_FakeGraph(sleep_seconds=1.0), timeout_seconds=0.05)

    result = await agent.run(_initial_state(iteration_count=1))

    assert result.success is False
    assert result.final_answer is None
    assert result.error == "Agent execution timed out"
    assert result.iterations == 1
