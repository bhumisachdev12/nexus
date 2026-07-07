import json
from pathlib import Path

import pytest

from nexus.agents.coding_agent import CodingAgent
from nexus.agents.general_agent import GeneralAgent
from nexus.agents.research_agent import ResearchAgent
from nexus.application.memory.memory_manager import MemoryManager
from nexus.application.tools.tool_executor import ToolExecutor
from nexus.application.tools.tool_registry import ToolRegistry
from nexus.infrastructure.prompts.file_prompt_loader import FilePromptLoader
from tests.fakes.embedding_provider import FakeEmbeddingProvider
from tests.fakes.scripted_llm_provider import ScriptedLLMProvider
from tests.fakes.vector_store import FakeVectorStore
from tests.fakes.working_memory_store import FakeWorkingMemoryStore

REPO_PROMPTS_DIR = str(Path(__file__).resolve().parents[3] / "prompts")


def _reply(final_answer: str) -> str:
    return json.dumps(
        {"thought": "done", "action": None, "action_input": None, "final_answer": final_answer}
    )


def _deps(reply: str):
    tool_registry = ToolRegistry()
    tool_executor = ToolExecutor(tool_registry)
    memory_manager = MemoryManager(
        FakeVectorStore(), FakeEmbeddingProvider(), FakeWorkingMemoryStore()
    )
    llm = ScriptedLLMProvider(replies=[reply])
    prompt_loader = FilePromptLoader(REPO_PROMPTS_DIR)
    return llm, tool_executor, tool_registry, memory_manager, prompt_loader


@pytest.mark.asyncio
async def test_general_agent_has_general_capability_and_runs() -> None:
    llm, tool_executor, tool_registry, memory_manager, prompt_loader = _deps(
        _reply("general answer")
    )
    agent = GeneralAgent(llm, tool_executor, tool_registry, memory_manager, prompt_loader)

    assert agent.capability == "general"
    result = await agent.run("do something general")

    assert result.success is True
    assert result.final_answer == "general answer"


@pytest.mark.asyncio
async def test_research_agent_has_research_capability_and_uses_its_own_prompt() -> None:
    llm, tool_executor, tool_registry, memory_manager, prompt_loader = _deps(
        _reply("research answer")
    )
    agent = ResearchAgent(llm, tool_executor, tool_registry, memory_manager, prompt_loader)

    assert agent.capability == "research"
    result = await agent.run("research something")

    assert result.success is True
    sent_prompt = llm.received_messages[0][0].content
    assert "research specialist" in sent_prompt


@pytest.mark.asyncio
async def test_coding_agent_has_coding_capability_and_uses_its_own_prompt() -> None:
    llm, tool_executor, tool_registry, memory_manager, prompt_loader = _deps(
        _reply("coding answer")
    )
    agent = CodingAgent(llm, tool_executor, tool_registry, memory_manager, prompt_loader)

    assert agent.capability == "coding"
    result = await agent.run("write some code")

    assert result.success is True
    sent_prompt = llm.received_messages[0][0].content
    assert "coding specialist" in sent_prompt
