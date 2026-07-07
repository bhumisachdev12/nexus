import pytest

from nexus.agents.graph.nodes.finish import finish_node
from nexus.core.entities.agent import ReasoningStep


def _state(**overrides):
    base = {
        "task": "task",
        "conversation_id": None,
        "conversation": [],
        "working_memory": [],
        "retrieved_memories": [],
        "tool_history": [],
        "observations": [],
        "reasoning_steps": [],
        "iteration_count": 1,
        "max_iterations": 5,
        "final_answer": None,
    }
    base.update(overrides)
    return base


@pytest.mark.asyncio
async def test_leaves_a_real_final_answer_untouched() -> None:
    update = await finish_node(_state(final_answer="42"))

    assert update == {}


@pytest.mark.asyncio
async def test_fills_in_fallback_when_max_iterations_reached() -> None:
    state = _state(final_answer=None, iteration_count=5, max_iterations=5)

    update = await finish_node(state)

    assert "maximum number of reasoning steps" in update["final_answer"]


@pytest.mark.asyncio
async def test_fills_in_fallback_when_tool_loop_detected() -> None:
    repeated = ReasoningStep(thought="t", tool_name="calc", tool_arguments={"x": 1})
    state = _state(
        final_answer=None,
        iteration_count=3,
        max_iterations=10,
        reasoning_steps=[repeated, repeated, repeated],
    )

    update = await finish_node(state)

    assert "repeated tool-call loop" in update["final_answer"]
