from typing import Any

from nexus.agents.graph.edges import detected_tool_loop, reached_max_iterations
from nexus.agents.graph.state import AgentState


async def finish_node(state: AgentState) -> dict[str, Any]:
    """Terminal node. Fills in a fallback answer if we got here via a safety
    limit rather than the model actually concluding the task.
    """
    if state["final_answer"] is not None:
        return {}
    return {"final_answer": _fallback_answer(state)}


def _fallback_answer(state: AgentState) -> str:
    if reached_max_iterations(state):
        return "Unable to complete the task within the maximum number of reasoning steps."
    if detected_tool_loop(state):
        return "Unable to complete the task safely — a repeated tool-call loop was detected."
    return "Unable to complete the task."
