from uuid import uuid4

import pytest

from nexus.agents.orchestrator import Orchestrator
from nexus.agents.registry import AgentRegistry
from nexus.agents.task_graph import TaskGraph
from nexus.core.entities.task import Task, TaskStatus
from tests.fakes.specialized_agent import FakeSpecializedAgent


def _task(**overrides) -> Task:
    defaults = {
        "id": uuid4(),
        "title": "task",
        "description": "do something",
        "objective": "objective",
        "assigned_agent": "general",
    }
    defaults.update(overrides)
    return Task(**defaults)


@pytest.mark.asyncio
async def test_runs_a_single_task_to_completion() -> None:
    registry = AgentRegistry()
    registry.register(FakeSpecializedAgent("general", final_answer="42"))
    graph = TaskGraph()
    graph.add_task(_task(title="only task"))

    result = await Orchestrator(registry).run("objective", graph)

    assert result.final_answer == "42"
    assert [t.title for t in result.completed_tasks] == ["only task"]
    assert result.failed_tasks == []
    assert result.total_duration_seconds >= 0


@pytest.mark.asyncio
async def test_dispatches_dependent_tasks_in_order() -> None:
    registry = AgentRegistry()
    registry.register(FakeSpecializedAgent("general", final_answer="final"))
    graph = TaskGraph()
    a = _task(title="a")
    graph.add_task(a)
    b = _task(title="b", dependencies=[a.id])
    graph.add_task(b)

    result = await Orchestrator(registry).run("objective", graph)

    assert {t.title for t in result.completed_tasks} == {"a", "b"}
    assert a.completed_at is not None
    assert b.completed_at is not None


@pytest.mark.asyncio
async def test_selects_agent_by_capability_and_falls_back_to_general() -> None:
    registry = AgentRegistry()
    general = FakeSpecializedAgent("general", final_answer="g")
    research = FakeSpecializedAgent("research", final_answer="r")
    registry.register(general)
    registry.register(research)
    graph = TaskGraph()
    graph.add_task(_task(title="research task", assigned_agent="research"))
    graph.add_task(_task(title="unmatched task", assigned_agent="nonexistent-capability"))

    await Orchestrator(registry).run("objective", graph)

    assert research.call_count == 1
    assert general.call_count == 1


@pytest.mark.asyncio
async def test_failed_task_blocks_its_dependents_but_others_still_complete() -> None:
    registry = AgentRegistry()
    failing = FakeSpecializedAgent("research", fail_times=999)
    succeeding = FakeSpecializedAgent("general", final_answer="ok")
    registry.register(succeeding)
    registry.register(failing)

    graph = TaskGraph()
    a = _task(title="fails", assigned_agent="research")
    graph.add_task(a)
    dependent = _task(title="blocked-by-a", dependencies=[a.id])
    graph.add_task(dependent)
    independent = _task(title="independent")
    graph.add_task(independent)

    result = await Orchestrator(registry, max_retries=0).run("objective", graph)

    assert a.status == TaskStatus.FAILED
    assert dependent.status == TaskStatus.BLOCKED
    assert independent.status == TaskStatus.COMPLETED
    assert {t.title for t in result.failed_tasks} == {"fails"}
    assert {t.title for t in result.skipped_tasks} == {"blocked-by-a"}


@pytest.mark.asyncio
async def test_retries_a_transiently_failing_task_until_success() -> None:
    registry = AgentRegistry()
    agent = FakeSpecializedAgent("general", fail_times=1, final_answer="recovered")
    registry.register(agent)
    graph = TaskGraph()
    graph.add_task(_task())

    result = await Orchestrator(registry, max_retries=2).run("objective", graph)

    assert agent.call_count == 2
    assert result.completed_tasks[0].result == "recovered"
    assert result.completed_tasks[0].retry_count == 1


@pytest.mark.asyncio
async def test_exhausting_retries_marks_task_failed() -> None:
    registry = AgentRegistry()
    agent = FakeSpecializedAgent("general", fail_times=999)
    registry.register(agent)
    graph = TaskGraph()
    task = _task()
    graph.add_task(task)

    result = await Orchestrator(registry, max_retries=1).run("objective", graph)

    assert agent.call_count == 2  # initial attempt + 1 retry
    assert task.status == TaskStatus.FAILED
    assert result.failed_tasks == [task]


@pytest.mark.asyncio
async def test_task_timeout_is_treated_as_a_failure() -> None:
    registry = AgentRegistry()
    agent = FakeSpecializedAgent("general", sleep_seconds=1.0)
    registry.register(agent)
    graph = TaskGraph()
    graph.add_task(_task())

    result = await Orchestrator(registry, max_retries=0, task_timeout_seconds=0.05).run(
        "objective", graph
    )

    assert len(result.failed_tasks) == 1
    assert "timed out" in result.timeline[0].error


@pytest.mark.asyncio
async def test_agent_exception_is_caught_and_treated_as_a_failure() -> None:
    registry = AgentRegistry()
    agent = FakeSpecializedAgent("general", raise_times=999)
    registry.register(agent)
    graph = TaskGraph()
    graph.add_task(_task())

    result = await Orchestrator(registry, max_retries=0).run("objective", graph)

    assert len(result.failed_tasks) == 1
    assert "simulated agent crash" in result.timeline[0].error


@pytest.mark.asyncio
async def test_final_answer_is_built_from_sink_tasks_only() -> None:
    registry = AgentRegistry()
    registry.register(FakeSpecializedAgent("general", final_answer="answer"))
    graph = TaskGraph()
    a = _task(title="a")
    graph.add_task(a)
    b = _task(title="b", dependencies=[a.id])
    graph.add_task(b)

    result = await Orchestrator(registry).run("objective", graph)

    # "a" has a dependent ("b"), so only "b"'s result should appear in the final answer
    assert result.final_answer == "answer"
    assert result.final_answer.count("answer") == 1


@pytest.mark.asyncio
async def test_timeline_records_tool_calls_and_memory_retrievals() -> None:
    registry = AgentRegistry()
    registry.register(FakeSpecializedAgent("general", tool_call_count=3))
    graph = TaskGraph()
    graph.add_task(_task())

    result = await Orchestrator(registry).run("objective", graph)

    record = result.timeline[0]
    assert record.tool_calls == 3
    assert record.memory_retrievals == 1
    assert record.success is True


@pytest.mark.asyncio
async def test_context_includes_completed_dependency_results() -> None:
    registry = AgentRegistry()
    agent = FakeSpecializedAgent("general", final_answer="final")
    registry.register(agent)
    graph = TaskGraph()
    a = _task(title="Gather facts")
    graph.add_task(a)
    b = _task(title="Summarize", dependencies=[a.id])
    graph.add_task(b)

    await Orchestrator(registry).run("Overall goal", graph)

    # first call is for "a" (no deps yet completed), second is for "b"
    first_prompt, second_prompt = agent.received_prompts
    assert "Overall goal" in first_prompt
    assert "Gather facts" not in second_prompt or "Relevant results" in second_prompt
    assert "Relevant results from completed prerequisite tasks" in second_prompt
    assert "done" in second_prompt or "final" in second_prompt
