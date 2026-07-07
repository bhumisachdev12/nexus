import json
import sys
from pathlib import Path
from uuid import uuid4

import pytest

from nexus.agents.general_agent import GeneralAgent
from nexus.agents.orchestrator import Orchestrator
from nexus.agents.registry import AgentRegistry
from nexus.agents.task_graph import TaskGraph
from nexus.application.memory.memory_manager import MemoryManager
from nexus.application.tools.tool_executor import ToolExecutor
from nexus.application.tools.tool_registry import ToolRegistry
from nexus.core.entities.task import Task
from nexus.infrastructure.mcp.client import MCPClient
from nexus.infrastructure.mcp.registry import MCPRegistry
from nexus.infrastructure.mcp.transport import StdioTransport
from nexus.infrastructure.prompts.file_prompt_loader import FilePromptLoader
from tests.fakes.embedding_provider import FakeEmbeddingProvider
from tests.fakes.scripted_llm_provider import ScriptedLLMProvider
from tests.fakes.vector_store import FakeVectorStore
from tests.fakes.working_memory_store import FakeWorkingMemoryStore

REPO_ROOT = Path(__file__).resolve().parents[3]
FAKE_SERVER_SCRIPT = REPO_ROOT / "tests" / "fixtures" / "fake_mcp_server.py"
REPO_PROMPTS_DIR = str(REPO_ROOT / "prompts")


def _think_reply(*, action=None, action_input=None, final_answer=None) -> str:
    return json.dumps(
        {
            "thought": "working",
            "action": action,
            "action_input": action_input,
            "final_answer": final_answer,
        }
    )


@pytest.mark.asyncio
async def test_orchestrated_task_uses_an_mcp_tool_with_no_special_handling() -> None:
    """An MCP tool is invoked by an orchestrated task exactly like a local
    tool would be — no MCP-aware code anywhere in agents/orchestrator.py,
    registry.py, or the specialized agents (requirement 9).
    """
    tool_registry = ToolRegistry()
    tool_executor = ToolExecutor(tool_registry)
    mcp_registry = MCPRegistry(tool_registry)
    mcp_client = MCPClient(
        "fake-server",
        lambda: StdioTransport(command=[sys.executable, str(FAKE_SERVER_SCRIPT)]),
    )

    memory_manager = MemoryManager(
        FakeVectorStore(), FakeEmbeddingProvider(), FakeWorkingMemoryStore()
    )
    prompt_loader = FilePromptLoader(REPO_PROMPTS_DIR)

    llm = ScriptedLLMProvider(
        replies=[
            _think_reply(action="fake-server.echo", action_input={"text": "orchestrated call"}),
            _think_reply(final_answer="Echo confirmed: orchestrated call"),
        ]
    )

    registry = AgentRegistry()
    registry.register(
        GeneralAgent(llm, tool_executor, tool_registry, memory_manager, prompt_loader)
    )
    orchestrator = Orchestrator(registry)

    try:
        await mcp_registry.add_server("fake-server", mcp_client)

        graph = TaskGraph()
        graph.add_task(
            Task(
                id=uuid4(),
                title="Echo via MCP",
                description="Call the fake-server echo tool.",
                objective="Prove MCP tools work through orchestration",
                assigned_agent="general",
            )
        )

        result = await orchestrator.run("Prove MCP tools work through orchestration", graph)

        assert result.completed_tasks[0].result == "Echo confirmed: orchestrated call"
        assert result.timeline[0].tool_calls == 1
    finally:
        await mcp_registry.remove_server("fake-server")
