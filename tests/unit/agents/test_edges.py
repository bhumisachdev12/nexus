from nexus.agents.graph.edges import detected_tool_loop, reached_max_iterations, route_after_think
from nexus.core.entities.agent import ReasoningStep


def _state(**overrides):
    base = {
        "task": "task",
        "conversation_id": None,
        "conversation": [],
        "working_memory": [],
        "retrieved_memories": [],
        "tool_history": [],
        "observations": [],
        "reasoning_steps": [],
        "iteration_count": 0,
        "max_iterations": 5,
        "final_answer": None,
    }
    base.update(overrides)
    return base


def test_routes_to_act_when_last_step_names_a_tool() -> None:
    state = _state(reasoning_steps=[ReasoningStep(thought="t", tool_name="calculator")])

    assert route_after_think(state) == "act"


def test_routes_to_finish_when_final_answer_present() -> None:
    state = _state(final_answer="42")

    assert route_after_think(state) == "finish"


def test_routes_to_think_when_inconclusive() -> None:
    state = _state(reasoning_steps=[ReasoningStep(thought="hmm", tool_name=None)])

    assert route_after_think(state) == "think"


def test_routes_to_finish_when_max_iterations_reached() -> None:
    state = _state(
        iteration_count=5,
        max_iterations=5,
        reasoning_steps=[ReasoningStep(thought="t", tool_name="calculator")],
    )

    assert route_after_think(state) == "finish"


def test_routes_to_finish_when_tool_loop_detected() -> None:
    repeated = ReasoningStep(thought="t", tool_name="calc", tool_arguments={"x": 1})
    state = _state(reasoning_steps=[repeated, repeated, repeated])

    assert route_after_think(state) == "finish"


def test_reached_max_iterations_true_at_boundary() -> None:
    assert reached_max_iterations(_state(iteration_count=5, max_iterations=5)) is True
    assert reached_max_iterations(_state(iteration_count=4, max_iterations=5)) is False


def test_detected_tool_loop_requires_identical_name_and_arguments() -> None:
    same = ReasoningStep(thought="t", tool_name="calc", tool_arguments={"x": 1})
    different = ReasoningStep(thought="t", tool_name="calc", tool_arguments={"x": 2})

    assert detected_tool_loop(_state(reasoning_steps=[same, same, same])) is True
    assert detected_tool_loop(_state(reasoning_steps=[same, different, same])) is False


def test_detected_tool_loop_false_below_threshold() -> None:
    same = ReasoningStep(thought="t", tool_name="calc", tool_arguments={"x": 1})

    assert detected_tool_loop(_state(reasoning_steps=[same, same])) is False


def test_detected_tool_loop_false_when_no_tool_called() -> None:
    thinking_only = ReasoningStep(thought="just thinking", tool_name=None)

    assert detected_tool_loop(_state(reasoning_steps=[thinking_only] * 3)) is False
