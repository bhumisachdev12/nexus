from uuid import UUID

from nexus.agents.react_agent import ReActAgent
from nexus.application.memory.memory_manager import MemoryManager
from nexus.application.tools.tool_executor import ToolExecutor
from nexus.application.tools.tool_registry import ToolRegistry
from nexus.core.entities.agent import AgentResult
from nexus.core.ports.llm_provider import LLMProvider
from nexus.core.ports.prompt_loader import PromptLoader

RESEARCH_PROMPT_NAME = "agents/research_system.md"


class ResearchAgent:
    """Specialized for gathering, comparing, and synthesizing information.

    Composes `ReActAgent` with the research persona (`research_system.md`);
    the only difference from `GeneralAgent` is which prompt gets loaded —
    the reasoning loop, memory retrieval, and tool execution are identical.
    """

    capability = "research"

    def __init__(
        self,
        llm_provider: LLMProvider,
        tool_executor: ToolExecutor,
        tool_registry: ToolRegistry,
        memory_manager: MemoryManager,
        prompt_loader: PromptLoader,
        **react_agent_kwargs: object,
    ) -> None:
        react_agent_kwargs.setdefault("prompt_name", RESEARCH_PROMPT_NAME)
        self._react_agent = ReActAgent(
            llm_provider,
            tool_executor,
            tool_registry,
            memory_manager,
            prompt_loader,
            **react_agent_kwargs,
        )

    async def run(self, prompt: str, *, conversation_id: UUID | None = None) -> AgentResult:
        return await self._react_agent.run(prompt, conversation_id=conversation_id)
