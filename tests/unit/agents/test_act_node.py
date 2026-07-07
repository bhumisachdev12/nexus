import pytest

from nexus.agents.graph.nodes.act import act_node
from nexus.application.tools.tool_executor import ToolExecutor
from nexus.application.tools.tool_registry import ToolRegistry
from nexus.core.entities.agent import ReasoningStep
from tests.fakes.tool import FakeTool, make_spec


def _state(reasoning_steps):
    return {
        "task": "task",
        "conversation_id": None,
        "conversation": [],
        "working_memory": [],
        "retrieved_memories": [],
        "tool_history": [],
        "observations": [],
        "reasoning_steps": reasoning_steps,
        "iteration_count": 1,
        "max_iterations": 5,
        "final_answer": None,
    }


@pytest.mark.asyncio
async def test_executes_the_tool_named_in_the_last_reasoning_step() -> None:
    registry = ToolRegistry()
    tool = FakeTool(make_spec(name="calculator"), result={"result": 4})
    registry.register(tool)
    executor = ToolExecutor(registry)
    state = _state([ReasoningStep(thought="t", tool_name="calculator", tool_arguments={"x": 1})])

    update = await act_node(state, tool_executor=executor)

    result = update["tool_history"][0]
    assert result.success is True
    assert result.output == {"result": 4}
    assert tool.call_count == 1


@pytest.mark.asyncio
async def test_missing_tool_name_raises_runtime_error() -> None:
    executor = ToolExecutor(ToolRegistry())
    state = _state([ReasoningStep(thought="t", tool_name=None)])

    with pytest.raises(RuntimeError):
        await act_node(state, tool_executor=executor)


@pytest.mark.asyncio
async def test_passes_through_granted_permissions() -> None:
    registry = ToolRegistry()
    spec = make_spec(name="restricted", permissions=frozenset({"scary:action"}))
    registry.register(FakeTool(spec))
    executor = ToolExecutor(registry)
    state = _state([ReasoningStep(thought="t", tool_name="restricted", tool_arguments={})])

    update = await act_node(state, tool_executor=executor, granted_permissions=frozenset())

    result = update["tool_history"][0]
    assert result.success is False
    assert result.error.code == "permission_denied"
