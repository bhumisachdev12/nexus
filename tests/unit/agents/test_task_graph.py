from uuid import uuid4

import pytest

from nexus.agents.task_graph import TaskCycleError, TaskGraph, TaskNotFoundError
from nexus.core.entities.task import Task, TaskStatus


def _task(**overrides) -> Task:
    defaults = {
        "id": uuid4(),
        "title": "task",
        "description": "do something",
        "objective": "objective",
    }
    defaults.update(overrides)
    return Task(**defaults)


def test_add_and_get_task() -> None:
    graph = TaskGraph()
    task = _task()

    graph.add_task(task)

    assert graph.get(task.id) is task


def test_get_unknown_task_raises_not_found() -> None:
    graph = TaskGraph()

    with pytest.raises(TaskNotFoundError):
        graph.get(uuid4())


def test_add_task_rejects_self_dependency() -> None:
    graph = TaskGraph()
    task_id = uuid4()
    task = _task(id=task_id, dependencies=[task_id])

    with pytest.raises(TaskCycleError):
        graph.add_task(task)


def test_add_task_rejects_missing_dependency() -> None:
    graph = TaskGraph()
    task = _task(dependencies=[uuid4()])

    with pytest.raises(TaskNotFoundError):
        graph.add_task(task)


def test_remove_task() -> None:
    graph = TaskGraph()
    task = _task()
    graph.add_task(task)

    graph.remove_task(task.id)

    with pytest.raises(TaskNotFoundError):
        graph.get(task.id)


def test_dependencies_and_dependents_lookup() -> None:
    graph = TaskGraph()
    a = _task(title="a")
    graph.add_task(a)
    b = _task(title="b", dependencies=[a.id])
    graph.add_task(b)

    assert graph.dependencies_of(b.id) == [a]
    assert graph.dependents_of(a.id) == [b]


def test_ready_tasks_only_includes_tasks_with_completed_dependencies() -> None:
    graph = TaskGraph()
    a = _task(title="a")
    graph.add_task(a)
    b = _task(title="b", dependencies=[a.id])
    graph.add_task(b)

    assert graph.ready_tasks() == [a]

    a.status = TaskStatus.COMPLETED
    assert graph.ready_tasks() == [b]


def test_completed_and_failed_tasks() -> None:
    graph = TaskGraph()
    a = _task(title="a", status=TaskStatus.COMPLETED)
    b = _task(title="b", status=TaskStatus.FAILED)
    graph.add_task(a)
    graph.add_task(b)

    assert graph.completed_tasks() == [a]
    assert graph.failed_tasks() == [b]


def test_mark_blocked_tasks_propagates_transitively() -> None:
    graph = TaskGraph()
    a = _task(title="a", status=TaskStatus.FAILED)
    graph.add_task(a)
    b = _task(title="b", dependencies=[a.id])
    graph.add_task(b)
    c = _task(title="c", dependencies=[b.id])
    graph.add_task(c)

    changed = graph.mark_blocked_tasks()

    assert {t.title for t in changed} == {"b", "c"}
    assert b.status == TaskStatus.BLOCKED
    assert c.status == TaskStatus.BLOCKED


def test_mark_blocked_tasks_is_a_no_op_when_nothing_blocked() -> None:
    graph = TaskGraph()
    graph.add_task(_task())

    assert graph.mark_blocked_tasks() == []


def test_is_complete() -> None:
    graph = TaskGraph()
    a = _task(status=TaskStatus.PENDING)
    graph.add_task(a)

    assert graph.is_complete() is False

    a.status = TaskStatus.COMPLETED
    assert graph.is_complete() is True


def test_topological_order_respects_dependencies() -> None:
    graph = TaskGraph()
    a = _task(title="a")
    graph.add_task(a)
    b = _task(title="b", dependencies=[a.id])
    graph.add_task(b)
    c = _task(title="c", dependencies=[a.id, b.id])
    graph.add_task(c)

    order = [t.title for t in graph.topological_order()]

    assert order.index("a") < order.index("b") < order.index("c")


def test_topological_order_detects_a_cycle_introduced_via_direct_mutation() -> None:
    graph = TaskGraph()
    a = _task(title="a")
    graph.add_task(a)
    b = _task(title="b", dependencies=[a.id])
    graph.add_task(b)

    # Cycles can't be built through add_task's invariants, so simulate one by
    # mutating an already-added task's dependencies directly.
    a.dependencies.append(b.id)

    with pytest.raises(TaskCycleError):
        graph.topological_order()
