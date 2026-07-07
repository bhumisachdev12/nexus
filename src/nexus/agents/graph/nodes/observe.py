from typing import Any

from nexus.agents.graph.state import AgentState


async def observe_node(state: AgentState) -> dict[str, Any]:
    """Turn the last tool result into a plain-text observation.

    Appends to both `observations` (the raw log) and `working_memory`
    (what `think`'s prompt shows next iteration) — for a ReAct loop these
    are the same content, kept as separate fields per the required
    `AgentState` shape.
    """
    last_result = state["tool_history"][-1]
    if last_result.success:
        observation = f"Tool '{last_result.tool_name}' succeeded: {last_result.output}"
    else:
        observation = f"Tool '{last_result.tool_name}' failed: {last_result.error.message}"

    return {"observations": [observation], "working_memory": [observation]}
