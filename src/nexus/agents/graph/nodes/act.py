from typing import Any

from nexus.agents.graph.state import AgentState
from nexus.application.tools.tool_executor import ToolExecutor


async def act_node(
    state: AgentState,
    *,
    tool_executor: ToolExecutor,
    granted_permissions: frozenset[str] | None = None,
) -> dict[str, Any]:
    """Execute the tool the last `think` step decided on — via `ToolExecutor` only.

    Never calls a `Tool.run()` directly: validation, permission checks,
    timeout, retries, and structured error reporting all come from
    `ToolExecutor`, exactly as they would for any other caller. This is
    also why an MCP-backed tool needs no special handling here (requirement
    7) — `tool_executor.execute` doesn't know or care where a tool came from.
    """
    last_step = state["reasoning_steps"][-1]
    if last_step.tool_name is None:
        # route_after_think only routes here when the last step named a tool;
        # reaching this means the graph was wired incorrectly, not a runtime input error.
        raise RuntimeError("act_node reached with no tool_name on the last reasoning step")

    result = await tool_executor.execute(
        last_step.tool_name,
        last_step.tool_arguments or {},
        granted_permissions=granted_permissions,
    )
    return {"tool_history": [result]}
