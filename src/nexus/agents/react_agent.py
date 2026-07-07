from functools import partial
from uuid import UUID

from nexus.agents.base_agent import BaseAgent
from nexus.agents.graph.builder import build_react_graph
from nexus.agents.graph.nodes.act import act_node
from nexus.agents.graph.nodes.finish import finish_node
from nexus.agents.graph.nodes.observe import observe_node
from nexus.agents.graph.nodes.think import think_node
from nexus.agents.graph.state import AgentState
from nexus.application.memory.memory_manager import MemoryManager
from nexus.application.tools.tool_executor import ToolExecutor
from nexus.application.tools.tool_registry import ToolRegistry
from nexus.core.entities.agent import AgentResult
from nexus.core.entities.conversation import Message
from nexus.core.entities.memory import MemoryType
from nexus.core.ports.llm_provider import LLMProvider
from nexus.core.ports.prompt_loader import PromptLoader

REACT_SYSTEM_PROMPT_NAME = "agents/react_system.md"
DEFAULT_MAX_ITERATIONS = 10
DEFAULT_TIMEOUT_SECONDS = 120.0


class ReActAgent:
    """Think -> (tool?) -> Act -> Observe -> Think... -> Finish.

    Composes a `BaseAgent` rather than subclassing it: `BaseAgent` only
    knows how to run a compiled graph to completion, and `ReActAgent` is
    responsible for building the ReAct-shaped graph and wiring its nodes
    to concrete `LLMProvider`/`ToolExecutor`/`MemoryManager` dependencies,
    plus the memory retrieve-before/store-after steps that live outside
    the graph entirely (see `run()`).
    """

    def __init__(
        self,
        llm_provider: LLMProvider,
        tool_executor: ToolExecutor,
        tool_registry: ToolRegistry,
        memory_manager: MemoryManager,
        prompt_loader: PromptLoader,
        *,
        prompt_name: str = REACT_SYSTEM_PROMPT_NAME,
        max_iterations: int = DEFAULT_MAX_ITERATIONS,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        granted_permissions: frozenset[str] | None = None,
    ) -> None:
        """`prompt_name` lets a caller supply a different system prompt (e.g. a
        specialized agent's persona) without touching any reasoning logic here —
        see `agents/research_agent.py`/`agents/coding_agent.py` for the pattern.
        """
        self._memory_manager = memory_manager
        self._max_iterations = max_iterations

        prompt_template = prompt_loader.load(prompt_name)
        think = partial(
            think_node,
            llm_provider=llm_provider,
            prompt_template=prompt_template,
            tool_specs=tool_registry.list_tools(),
        )
        act = partial(
            act_node, tool_executor=tool_executor, granted_permissions=granted_permissions
        )

        graph = build_react_graph(think=think, act=act, observe=observe_node, finish=finish_node)
        self._base_agent = BaseAgent(graph, timeout_seconds=timeout_seconds)

    async def run(
        self,
        task: str,
        *,
        conversation: list[Message] | None = None,
        conversation_id: UUID | None = None,
    ) -> AgentResult:
        retrieved_memories = await self._memory_manager.retrieve(
            task, conversation_id=conversation_id
        )

        initial_state: AgentState = {
            "task": task,
            "conversation_id": conversation_id,
            "conversation": conversation or [],
            "working_memory": [],
            "retrieved_memories": retrieved_memories,
            "tool_history": [],
            "observations": [],
            "reasoning_steps": [],
            "iteration_count": 0,
            "max_iterations": self._max_iterations,
            "final_answer": None,
        }

        result = await self._base_agent.run(initial_state)

        # `success` already implies a genuine (non-fallback) final_answer —
        # see BaseAgent's docstring for why safety-cutoff runs aren't "success."
        if result.success:
            await self._memory_manager.store(
                f"Task: {task}\nAnswer: {result.final_answer}",
                MemoryType.EPISODIC,
                source="agent",
                conversation_id=conversation_id,
            )

        return result
