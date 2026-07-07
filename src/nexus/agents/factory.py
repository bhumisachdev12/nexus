from nexus.agents.coding_agent import CodingAgent
from nexus.agents.general_agent import GeneralAgent
from nexus.agents.registry import AgentRegistry
from nexus.agents.research_agent import ResearchAgent
from nexus.application.memory.memory_manager import MemoryManager
from nexus.application.tools.tool_executor import ToolExecutor
from nexus.application.tools.tool_registry import ToolRegistry
from nexus.core.ports.llm_provider import LLMProvider
from nexus.core.ports.prompt_loader import PromptLoader


def build_agent_registry(
    llm_provider: LLMProvider,
    tool_executor: ToolExecutor,
    tool_registry: ToolRegistry,
    memory_manager: MemoryManager,
    prompt_loader: PromptLoader,
) -> AgentRegistry:
    """Register every built-in specialized agent.

    Kept out of `config/container.py` so the container doesn't need to
    know each specialized agent's constructor shape — mirrors
    `infrastructure/tools/factory.build_default_registry`.
    """
    registry = AgentRegistry()
    registry.register(
        GeneralAgent(llm_provider, tool_executor, tool_registry, memory_manager, prompt_loader)
    )
    registry.register(
        ResearchAgent(llm_provider, tool_executor, tool_registry, memory_manager, prompt_loader)
    )
    registry.register(
        CodingAgent(llm_provider, tool_executor, tool_registry, memory_manager, prompt_loader)
    )
    return registry
