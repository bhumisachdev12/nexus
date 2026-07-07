from nexus.agents.graph.state import AgentState

REPEATED_TOOL_THRESHOLD = 3


def route_after_think(state: AgentState) -> str:
    """Decide what happens after a `think` step: act, finish, or think again.

    Safety checks (max iterations, a repeated-tool-call loop) are
    evaluated before anything else and force "finish" regardless of what
    the model decided — this is the loop-prevention/safety mechanism
    requirement 9 asks for, and it lives here rather than inside `think`
    so it can never be skipped by a model that ignores instructions.
    """
    if reached_max_iterations(state) or detected_tool_loop(state):
        return "finish"
    if state["final_answer"] is not None:
        return "finish"

    last_step = state["reasoning_steps"][-1] if state["reasoning_steps"] else None
    if last_step is not None and last_step.tool_name is not None:
        return "act"
    return "think"


def reached_max_iterations(state: AgentState) -> bool:
    return state["iteration_count"] >= state["max_iterations"]


def detected_tool_loop(state: AgentState) -> bool:
    """True if the same (tool, arguments) pair was called repeatedly, back to back."""
    steps = state["reasoning_steps"]
    if len(steps) < REPEATED_TOOL_THRESHOLD:
        return False

    recent = steps[-REPEATED_TOOL_THRESHOLD:]
    calls = {(step.tool_name, _freeze(step.tool_arguments)) for step in recent}
    return len(calls) == 1 and recent[0].tool_name is not None


def _freeze(arguments: dict | None) -> tuple:
    if not arguments:
        return ()
    return tuple(sorted(arguments.items()))
