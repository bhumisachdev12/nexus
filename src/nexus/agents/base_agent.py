import asyncio
from typing import Any

from nexus.agents.graph.edges import detected_tool_loop, reached_max_iterations
from nexus.agents.graph.state import AgentState
from nexus.core.entities.agent import AgentResult


class BaseAgent:
    """Drives a compiled LangGraph graph to completion and returns a structured `AgentResult`.

    Graph-agnostic on purpose: it only knows "run this graph on this
    initial state, respect a wall-clock timeout, extract a result." Any
    future agent type builds its own graph (via `graph/builder.py`) and
    hands it here rather than reimplementing this plumbing — `ReActAgent`
    composes over this class rather than subclassing it.

    "Success" means the graph reached `finish` because the model actually
    produced a final answer — not because a safety limit (max iterations /
    loop detection) forced a fallback answer, and not a hard timeout. This
    matters beyond just reporting: `ReActAgent` only writes a memory when
    `success` is true, so a safety-cutoff run correctly doesn't get stored
    as if the task were solved.
    """

    def __init__(self, graph: Any, *, timeout_seconds: float = 120.0) -> None:
        self._graph = graph
        self._timeout_seconds = timeout_seconds

    async def run(self, initial_state: AgentState) -> AgentResult:
        try:
            final_state = await asyncio.wait_for(
                self._graph.ainvoke(initial_state), timeout=self._timeout_seconds
            )
        except TimeoutError:
            return AgentResult(
                success=False,
                final_answer=None,
                reasoning_steps=initial_state["reasoning_steps"],
                iterations=initial_state["iteration_count"],
                error="Agent execution timed out",
            )

        hit_safety_limit = reached_max_iterations(final_state) or detected_tool_loop(final_state)
        return AgentResult(
            success=not hit_safety_limit,
            final_answer=final_state["final_answer"],
            reasoning_steps=final_state["reasoning_steps"],
            iterations=final_state["iteration_count"],
        )
