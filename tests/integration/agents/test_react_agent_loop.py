import json
from pathlib import Path

import pytest

from nexus.agents.react_agent import ReActAgent
from nexus.application.memory.memory_manager import MemoryManager
from nexus.application.tools.tool_executor import ToolExecutor
from nexus.application.tools.tool_registry import ToolRegistry
from nexus.core.entities.memory import MemoryType
from nexus.infrastructure.prompts.file_prompt_loader import FilePromptLoader
from nexus.infrastructure.tools.calculator_tool import calculator_tool
from tests.fakes.embedding_provider import FakeEmbeddingProvider
from tests.fakes.scripted_llm_provider import ScriptedLLMProvider
from tests.fakes.vector_store import FakeVectorStore
from tests.fakes.working_memory_store import FakeWorkingMemoryStore

REPO_PROMPTS_DIR = str(Path(__file__).resolve().parents[3] / "prompts")


def _think_reply(thought: str, *, action=None, action_input=None, final_answer=None) -> str:
    return json.dumps(
        {
            "thought": thought,
            "action": action,
            "action_input": action_input,
            "final_answer": final_answer,
        }
    )


def _make_agent(llm, *, max_iterations: int = 10) -> tuple[ReActAgent, FakeVectorStore]:
    registry = ToolRegistry()
    registry.register(calculator_tool)
    executor = ToolExecutor(registry)

    vector_store = FakeVectorStore()
    memory_manager = MemoryManager(vector_store, FakeEmbeddingProvider(), FakeWorkingMemoryStore())

    agent = ReActAgent(
        llm_provider=llm,
        tool_executor=executor,
        tool_registry=registry,
        memory_manager=memory_manager,
        prompt_loader=FilePromptLoader(REPO_PROMPTS_DIR),
        max_iterations=max_iterations,
    )
    return agent, vector_store


@pytest.mark.asyncio
async def test_full_react_loop_uses_a_tool_then_concludes() -> None:
    llm = ScriptedLLMProvider(
        replies=[
            _think_reply(
                "I should calculate this",
                action="calculator",
                action_input={"expression": "6 * 7"},
            ),
            _think_reply("I have the answer", final_answer="42"),
        ]
    )
    agent, vector_store = _make_agent(llm)

    result = await agent.run("What is 6 times 7?")

    assert result.success is True
    assert result.final_answer == "42"
    assert len(result.reasoning_steps) == 2
    assert result.reasoning_steps[0].tool_name == "calculator"
    assert result.iterations == 2

    # requirement 6: store() after successful completion
    assert len(vector_store._items) == 1
    stored = next(iter(vector_store._items.values()))
    assert "42" in stored["document"]


@pytest.mark.asyncio
async def test_retrieve_is_called_before_the_graph_runs() -> None:
    vector_store = FakeVectorStore()
    embeddings = FakeEmbeddingProvider()
    memory_manager = MemoryManager(vector_store, embeddings, FakeWorkingMemoryStore())
    await memory_manager.store("the user's name is Alex", MemoryType.SEMANTIC, source="test")

    registry = ToolRegistry()
    executor = ToolExecutor(registry)
    llm = ScriptedLLMProvider(replies=[_think_reply("done", final_answer="ok")])

    agent = ReActAgent(
        llm_provider=llm,
        tool_executor=executor,
        tool_registry=registry,
        memory_manager=memory_manager,
        prompt_loader=FilePromptLoader(REPO_PROMPTS_DIR),
    )

    await agent.run("What is the user's name?")

    sent_prompt = llm.received_messages[0][0].content
    assert "Alex" in sent_prompt


@pytest.mark.asyncio
async def test_repeated_tool_loop_is_detected_and_agent_stops() -> None:
    repeated_call = _think_reply(
        "trying again", action="calculator", action_input={"expression": "1 + 1"}
    )
    llm = ScriptedLLMProvider(replies=[repeated_call, repeated_call, repeated_call])
    agent, vector_store = _make_agent(llm, max_iterations=10)

    result = await agent.run("Loop forever")

    assert result.success is False
    assert "repeated tool-call loop" in result.final_answer
    assert result.iterations == 3
    # not a genuine success, so no memory should have been stored
    assert vector_store._items == {}


@pytest.mark.asyncio
async def test_max_iterations_forces_a_stop_when_llm_never_concludes() -> None:
    distinct_calls = [
        _think_reply(f"step {i}", action="calculator", action_input={"expression": f"{i} + 1"})
        for i in range(1, 3)
    ]
    llm = ScriptedLLMProvider(replies=distinct_calls)
    agent, _vector_store = _make_agent(llm, max_iterations=2)

    result = await agent.run("Never finish")

    assert result.success is False
    assert "maximum number of reasoning steps" in result.final_answer
    assert result.iterations == 2
