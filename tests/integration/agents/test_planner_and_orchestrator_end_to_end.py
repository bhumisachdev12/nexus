import json
from pathlib import Path

import pytest

from nexus.agents.coding_agent import CodingAgent
from nexus.agents.general_agent import GeneralAgent
from nexus.agents.orchestrator import Orchestrator
from nexus.agents.planner import Planner
from nexus.agents.registry import AgentRegistry
from nexus.agents.research_agent import ResearchAgent
from nexus.application.memory.memory_manager import MemoryManager
from nexus.application.tools.tool_executor import ToolExecutor
from nexus.application.tools.tool_registry import ToolRegistry
from nexus.core.entities.task import TaskStatus
from nexus.infrastructure.prompts.file_prompt_loader import FilePromptLoader
from tests.fakes.embedding_provider import FakeEmbeddingProvider
from tests.fakes.scripted_llm_provider import ScriptedLLMProvider
from tests.fakes.vector_store import FakeVectorStore
from tests.fakes.working_memory_store import FakeWorkingMemoryStore

REPO_PROMPTS_DIR = str(Path(__file__).resolve().parents[3] / "prompts")

OBJECTIVE = "Research the best vector databases, compare them, and produce a recommendation."


def _think_reply(final_answer: str) -> str:
    return json.dumps(
        {
            "thought": "concluding",
            "action": None,
            "action_input": None,
            "final_answer": final_answer,
        }
    )


def _plan_reply() -> str:
    return json.dumps(
        [
            {
                "title": "Research vector databases",
                "description": "Identify the leading candidate vector databases.",
                "agent_type": "research",
                "depends_on": [],
            },
            {
                "title": "Compare candidates",
                "description": "Compare the candidates on performance and ease of use.",
                "agent_type": "research",
                "depends_on": [0],
            },
            {
                "title": "Write recommendation",
                "description": "Recommend one database based on the comparison.",
                "agent_type": "general",
                "depends_on": [1],
            },
        ]
    )


@pytest.mark.asyncio
async def test_full_planner_and_orchestrator_pipeline_matches_success_criteria() -> None:
    prompt_loader = FilePromptLoader(REPO_PROMPTS_DIR)
    tool_registry = ToolRegistry()
    tool_executor = ToolExecutor(tool_registry)

    # One shared memory backend across every agent — "shared memory" (requirement 8).
    vector_store = FakeVectorStore()
    memory_manager = MemoryManager(vector_store, FakeEmbeddingProvider(), FakeWorkingMemoryStore())

    planner = Planner(ScriptedLLMProvider(replies=[_plan_reply()]), prompt_loader)

    research_llm = ScriptedLLMProvider(
        replies=[
            _think_reply("Milvus, Weaviate, and Qdrant are the leading candidates."),
            _think_reply("Qdrant offers the best balance of performance and ease of deployment."),
        ]
    )
    general_llm = ScriptedLLMProvider(replies=[_think_reply("Recommendation: use Qdrant.")])
    coding_llm = ScriptedLLMProvider(replies=[])

    registry = AgentRegistry()
    registry.register(
        GeneralAgent(general_llm, tool_executor, tool_registry, memory_manager, prompt_loader)
    )
    registry.register(
        ResearchAgent(research_llm, tool_executor, tool_registry, memory_manager, prompt_loader)
    )
    registry.register(
        CodingAgent(coding_llm, tool_executor, tool_registry, memory_manager, prompt_loader)
    )

    orchestrator = Orchestrator(registry)

    graph = await planner.plan(OBJECTIVE)
    result = await orchestrator.run(OBJECTIVE, graph)

    assert len(result.completed_tasks) == 3
    assert result.failed_tasks == []
    assert result.skipped_tasks == []

    # the sink task ("Write recommendation" has no dependents) drives the final answer
    assert result.final_answer == "Recommendation: use Qdrant."

    # the general agent's prompt included both research tasks' completed outputs
    recommend_prompt = general_llm.received_messages[0][0].content
    assert "Milvus, Weaviate, and Qdrant" in recommend_prompt
    assert "Qdrant offers the best balance" in recommend_prompt
    assert OBJECTIVE in recommend_prompt

    # each successful task stored a memory (requirement 8: store after success)
    assert len(vector_store._items) == 3

    for task in graph.all_tasks():
        assert task.status == TaskStatus.COMPLETED
        assert task.completed_at is not None


@pytest.mark.asyncio
async def test_a_failing_prerequisite_task_still_produces_a_partial_result() -> None:
    prompt_loader = FilePromptLoader(REPO_PROMPTS_DIR)
    tool_registry = ToolRegistry()
    tool_executor = ToolExecutor(tool_registry)
    memory_manager = MemoryManager(
        FakeVectorStore(), FakeEmbeddingProvider(), FakeWorkingMemoryStore()
    )

    planner = Planner(ScriptedLLMProvider(replies=[_plan_reply()]), prompt_loader)

    # research LLM returns unparseable garbage every time -> both research tasks fail
    research_llm = ScriptedLLMProvider(replies=["not valid json"] * 10)
    general_llm = ScriptedLLMProvider(replies=[_think_reply("unused")])

    registry = AgentRegistry()
    registry.register(
        GeneralAgent(general_llm, tool_executor, tool_registry, memory_manager, prompt_loader)
    )
    registry.register(
        ResearchAgent(research_llm, tool_executor, tool_registry, memory_manager, prompt_loader)
    )

    orchestrator = Orchestrator(registry, max_retries=0)
    graph = await planner.plan(OBJECTIVE)

    result = await orchestrator.run(OBJECTIVE, graph)

    research_task = next(t for t in graph.all_tasks() if t.title == "Research vector databases")
    compare_task = next(t for t in graph.all_tasks() if t.title == "Compare candidates")
    recommend_task = next(t for t in graph.all_tasks() if t.title == "Write recommendation")

    assert research_task.status == TaskStatus.FAILED
    assert compare_task.status == TaskStatus.BLOCKED
    assert recommend_task.status == TaskStatus.BLOCKED
    assert result.completed_tasks == []
    assert len(result.failed_tasks) == 1
    assert len(result.skipped_tasks) == 2
    assert result.final_answer == "No tasks completed successfully."
