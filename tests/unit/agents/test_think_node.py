import pytest

from nexus.agents.graph.nodes.think import think_node
from nexus.core.entities.tool import ToolSpec
from tests.fakes.scripted_llm_provider import ScriptedLLMProvider

PROMPT_TEMPLATE = (
    "Task: $$TASK$$\nTools: $$TOOLS$$\nMemories: $$MEMORIES$$\n"
    "Conversation: $$CONVERSATION$$\nSteps: $$REASONING_STEPS$$\nObservations: $$OBSERVATIONS$$"
)


def _state(**overrides):
    base = {
        "task": "What is 2 + 2?",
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


def _tool_spec() -> ToolSpec:
    return ToolSpec(
        name="calculator",
        description="Evaluate arithmetic",
        category="computation",
        parameters_schema={"type": "object"},
        result_schema={"type": "object"},
    )


@pytest.mark.asyncio
async def test_parses_tool_call_decision_and_increments_iteration() -> None:
    llm = ScriptedLLMProvider(
        replies=[
            '{"thought": "I should calculate", "action": "calculator", '
            '"action_input": {"expression": "2 + 2"}, "final_answer": null}'
        ]
    )

    update = await think_node(
        _state(), llm_provider=llm, prompt_template=PROMPT_TEMPLATE, tool_specs=[_tool_spec()]
    )

    step = update["reasoning_steps"][0]
    assert step.thought == "I should calculate"
    assert step.tool_name == "calculator"
    assert step.tool_arguments == {"expression": "2 + 2"}
    assert update["iteration_count"] == 1
    assert "final_answer" not in update


@pytest.mark.asyncio
async def test_parses_final_answer_decision() -> None:
    llm = ScriptedLLMProvider(
        replies=['{"thought": "Done", "action": null, "action_input": null, "final_answer": "4"}']
    )

    update = await think_node(
        _state(), llm_provider=llm, prompt_template=PROMPT_TEMPLATE, tool_specs=[]
    )

    assert update["final_answer"] == "4"
    assert update["reasoning_steps"][0].tool_name is None


@pytest.mark.asyncio
async def test_strips_markdown_code_fences_around_json() -> None:
    llm = ScriptedLLMProvider(
        replies=[
            '```json\n{"thought": "ok", "action": null, "action_input": null, '
            '"final_answer": "done"}\n```'
        ]
    )

    update = await think_node(
        _state(), llm_provider=llm, prompt_template=PROMPT_TEMPLATE, tool_specs=[]
    )

    assert update["final_answer"] == "done"


@pytest.mark.asyncio
async def test_malformed_json_is_treated_as_inconclusive() -> None:
    llm = ScriptedLLMProvider(replies=["not json at all"])

    update = await think_node(
        _state(), llm_provider=llm, prompt_template=PROMPT_TEMPLATE, tool_specs=[]
    )

    assert update["reasoning_steps"][0].tool_name is None
    assert "final_answer" not in update
    assert update["iteration_count"] == 1


@pytest.mark.asyncio
async def test_prompt_includes_task_and_tool_descriptions() -> None:
    llm = ScriptedLLMProvider(
        replies=['{"thought": "x", "action": null, "action_input": null, "final_answer": "y"}']
    )

    await think_node(
        _state(task="unique-task-marker"),
        llm_provider=llm,
        prompt_template=PROMPT_TEMPLATE,
        tool_specs=[_tool_spec()],
    )

    sent_prompt = llm.received_messages[0][0].content
    assert "unique-task-marker" in sent_prompt
    assert "calculator" in sent_prompt
