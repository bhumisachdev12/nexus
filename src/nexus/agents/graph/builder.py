from collections.abc import Callable
from typing import Any

from langgraph.graph import END, StateGraph

from nexus.agents.graph.edges import route_after_think
from nexus.agents.graph.state import AgentState

NodeFn = Callable[[AgentState], Any]


def build_react_graph(*, think: NodeFn, act: NodeFn, observe: NodeFn, finish: NodeFn) -> Any:
    """Wire the ReAct graph's shape: think -> (act -> observe -> think)* -> finish.

    Nodes are passed in already bound to their dependencies (LLMProvider,
    ToolExecutor, ...) via `functools.partial` in `react_agent.py` — this
    function only describes graph topology, matching "use LangGraph only
    for graph execution; planning logic remains Nexus code."
    """
    graph = StateGraph(AgentState)
    graph.add_node("think", think)
    graph.add_node("act", act)
    graph.add_node("observe", observe)
    graph.add_node("finish", finish)

    graph.set_entry_point("think")
    graph.add_conditional_edges(
        "think", route_after_think, {"act": "act", "finish": "finish", "think": "think"}
    )
    graph.add_edge("act", "observe")
    graph.add_edge("observe", "think")
    graph.add_edge("finish", END)

    return graph.compile()
