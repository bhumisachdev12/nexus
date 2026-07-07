from collections import deque
from uuid import UUID

from nexus.core.entities.task import Task, TaskStatus

_TERMINAL_STATUSES = frozenset(
    {TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.BLOCKED, TaskStatus.SKIPPED}
)
_BLOCKING_STATUSES = frozenset({TaskStatus.FAILED, TaskStatus.BLOCKED, TaskStatus.SKIPPED})
_PENDING_LIKE = frozenset({TaskStatus.PENDING, TaskStatus.READY})


class TaskGraphError(Exception):
    """Base class for TaskGraph errors — an agents-layer-local concern."""


class TaskNotFoundError(TaskGraphError):
    def __init__(self, task_id: object) -> None:
        super().__init__(f"Task not found: {task_id}")


class TaskCycleError(TaskGraphError):
    pass


class TaskGraph:
    """Tasks as a DAG: dependencies must already be present when a task is added,
    which is what makes cycles structurally impossible to construct (you can't
    depend on a task that doesn't exist yet) — `topological_order()` still
    verifies this via Kahn's algorithm as a defensive check.
    """

    def __init__(self) -> None:
        self._tasks: dict[UUID, Task] = {}

    def add_task(self, task: Task) -> None:
        if task.id in task.dependencies:
            raise TaskCycleError(f"Task {task.id} cannot depend on itself")
        missing = [d for d in task.dependencies if d not in self._tasks]
        if missing:
            raise TaskNotFoundError(missing[0])
        self._tasks[task.id] = task

    def remove_task(self, task_id: UUID) -> None:
        if task_id not in self._tasks:
            raise TaskNotFoundError(task_id)
        del self._tasks[task_id]

    def get(self, task_id: UUID) -> Task:
        task = self._tasks.get(task_id)
        if task is None:
            raise TaskNotFoundError(task_id)
        return task

    def all_tasks(self) -> list[Task]:
        return list(self._tasks.values())

    def dependencies_of(self, task_id: UUID) -> list[Task]:
        task = self.get(task_id)
        return [self._tasks[d] for d in task.dependencies if d in self._tasks]

    def dependents_of(self, task_id: UUID) -> list[Task]:
        return [t for t in self._tasks.values() if task_id in t.dependencies]

    def ready_tasks(self) -> list[Task]:
        """PENDING/READY tasks whose dependencies have all COMPLETED."""
        return [
            task
            for task in self._tasks.values()
            if task.status in _PENDING_LIKE
            and all(dep.status == TaskStatus.COMPLETED for dep in self.dependencies_of(task.id))
        ]

    def completed_tasks(self) -> list[Task]:
        return [t for t in self._tasks.values() if t.status == TaskStatus.COMPLETED]

    def failed_tasks(self) -> list[Task]:
        return [t for t in self._tasks.values() if t.status == TaskStatus.FAILED]

    def mark_blocked_tasks(self) -> list[Task]:
        """Transition PENDING/READY tasks with a failed/blocked/skipped dependency
        to BLOCKED. Iterates to a fixed point so blocking propagates transitively
        (A fails -> B blocked -> C, which depends on B, blocked too) in one call,
        regardless of insertion order.
        """
        all_changed: list[Task] = []
        while True:
            changed = [
                task
                for task in self._tasks.values()
                if task.status in _PENDING_LIKE
                and any(dep.status in _BLOCKING_STATUSES for dep in self.dependencies_of(task.id))
            ]
            if not changed:
                return all_changed
            for task in changed:
                task.status = TaskStatus.BLOCKED
            all_changed.extend(changed)

    def is_complete(self) -> bool:
        return all(t.status in _TERMINAL_STATUSES for t in self._tasks.values())

    def topological_order(self) -> list[Task]:
        in_degree = dict.fromkeys(self._tasks, 0)
        dependents: dict[UUID, list[UUID]] = {tid: [] for tid in self._tasks}
        for task in self._tasks.values():
            for dep_id in task.dependencies:
                if dep_id in self._tasks:
                    dependents[dep_id].append(task.id)
                    in_degree[task.id] += 1

        queue = deque(tid for tid, degree in in_degree.items() if degree == 0)
        order: list[Task] = []
        while queue:
            tid = queue.popleft()
            order.append(self._tasks[tid])
            for dependent_id in dependents[tid]:
                in_degree[dependent_id] -= 1
                if in_degree[dependent_id] == 0:
                    queue.append(dependent_id)

        if len(order) != len(self._tasks):
            raise TaskCycleError("Task graph contains a dependency cycle")
        return order
