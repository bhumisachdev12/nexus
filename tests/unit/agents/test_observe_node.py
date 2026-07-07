from uuid import uuid4

import pytest

from nexus.agents.graph.nodes.observe import observe_node
from nexus.core.entities.tool import ToolErrorInfo, ToolExecutionResult


def _state(tool_history):
    return {
        "task": "task",
        "conversation_id": None,
        "conversation": [],
        "working_memory": [],
        "retrieved_memories": [],
        "tool_history": tool_history,
        "observations": [],
        "reasoning_steps": [],
        "iteration_count": 1,
        "max_iterations": 5,
        "final_answer": None,
    }


@pytest.mark.asyncio
async def test_success_produces_a_success_observation() -> None:
    result = ToolExecutionResult(
        execution_id=uuid4(), tool_name="calculator", success=True, output={"result": 4}
    )

    update = await observe_node(_state([result]))

    assert "succeeded" in update["observations"][0]
    assert "calculator" in update["observations"][0]
    assert update["working_memory"] == update["observations"]


@pytest.mark.asyncio
async def test_failure_produces_a_failure_observation_with_error_message() -> None:
    result = ToolExecutionResult(
        execution_id=uuid4(),
        tool_name="calculator",
        success=False,
        error=ToolErrorInfo(code="execution_failed", message="division by zero"),
    )

    update = await observe_node(_state([result]))

    assert "failed" in update["observations"][0]
    assert "division by zero" in update["observations"][0]
