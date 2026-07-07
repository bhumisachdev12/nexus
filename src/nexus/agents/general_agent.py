from uuid import UUID

from nexus.agents.react_agent import ReActAgent
from nexus.application.memory.memory_manager import MemoryManager
from nexus.application.tools.tool_executor import ToolExecutor
from nexus.application.tools.tool_registry import ToolRegistry
from nexus.core.entities.agent import AgentResult
from nexus.core.ports.llm_provider import LLMProvider
from nexus.core.ports.prompt_loader import PromptLoader


class GeneralAgent:
    """The fallback agent for anything that doesn't need a specialist — and for
    final-synthesis tasks that combine other tasks' results.

    Composes `ReActAgent` with the default `react_system.md` persona; no
    reasoning logic of its own, per "agents never duplicate reasoning logic."
    """

    capability = "general"

    def __init__(
        self,
        llm_provider: LLMProvider,
        tool_executor: ToolExecutor,
        tool_registry: ToolRegistry,
        memory_manager: MemoryManager,
        prompt_loader: PromptLoader,
        **react_agent_kwargs: object,
    ) -> None:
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
