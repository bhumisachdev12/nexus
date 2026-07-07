import json
import sys
from pathlib import Path

import pytest

from nexus.agents.react_agent import ReActAgent
from nexus.application.memory.memory_manager import MemoryManager
from nexus.application.tools.tool_executor import ToolExecutor
from nexus.application.tools.tool_registry import ToolRegistry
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


def _think_reply(thought: str, *, action=None, action_input=None, final_answer=None) -> str:
    return json.dumps(
        {
            "thought": thought,
            "action": action,
            "action_input": action_input,
            "final_answer": final_answer,
        }
    )


@pytest.mark.asyncio
async def test_react_agent_calls_an_mcp_tool_with_no_special_handling() -> None:
    """Proves requirement 7: an MCP tool works through the ReAct loop exactly
    like a local one — the agent code never branches on "is this MCP."
    """
    tool_registry = ToolRegistry()
    tool_executor = ToolExecutor(tool_registry)
    mcp_registry = MCPRegistry(tool_registry)
    mcp_client = MCPClient(
        "fake-server",
        lambda: StdioTransport(command=[sys.executable, str(FAKE_SERVER_SCRIPT)]),
    )

    vector_store = FakeVectorStore()
    memory_manager = MemoryManager(vector_store, FakeEmbeddingProvider(), FakeWorkingMemoryStore())

    llm = ScriptedLLMProvider(
        replies=[
            _think_reply(
                "I'll use the echo tool",
                action="fake-server.echo",
                action_input={"text": "hello from the agent"},
            ),
            _think_reply("Got the echo back", final_answer="hello from the agent"),
        ]
    )

    try:
        await mcp_registry.add_server("fake-server", mcp_client)

        agent = ReActAgent(
            llm_provider=llm,
            tool_executor=tool_executor,
            tool_registry=tool_registry,
            memory_manager=memory_manager,
            prompt_loader=FilePromptLoader(REPO_PROMPTS_DIR),
        )

        result = await agent.run("Echo 'hello from the agent'")

        assert result.success is True
        assert result.final_answer == "hello from the agent"
        assert result.reasoning_steps[0].tool_name == "fake-server.echo"
        assert result.iterations == 2
    finally:
        await mcp_registry.remove_server("fake-server")
