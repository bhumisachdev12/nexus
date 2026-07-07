import asyncio
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

from nexus.agents.registry import AgentRegistry
from nexus.agents.task_graph import TaskGraph
from nexus.core.entities.agent import AgentResult
from nexus.core.entities.task import Task, TaskStatus

DEFAULT_MAX_RETRIES = 1
DEFAULT_TASK_TIMEOUT_SECONDS = 120.0


@dataclass
class TaskExecutionRecord:
    """One task's execution outcome — the observability unit `Orchestrator` records."""

    task_id: UUID
    task_title: str
    agent_capability: str
    success: bool
    attempts: int
    tool_calls: int
    memory_retrievals: int
    duration_seconds: float
    error: str | None = None


@dataclass
class OrchestrationResult:
    objective: str
    final_answer: str
    completed_tasks: list[Task] = field(default_factory=list)
    failed_tasks: list[Task] = field(default_factory=list)
    skipped_tasks: list[Task] = field(default_factory=list)
    timeline: list[TaskExecutionRecord] = field(default_factory=list)
    total_duration_seconds: float = 0.0


class Orchestrator:
    """Executes a `TaskGraph`, dispatching each ready task to a registered agent.

    Never reasons itself — it holds no `LLMProvider` and makes no LLM calls;
    all reasoning happens inside whichever `SpecializedAgent` gets
    dispatched. This class's whole job is graph traversal, retry/timeout
    policy, context assembly, and result aggregation.
    """

    def __init__(
        self,
        agent_registry: AgentRegistry,
        *,
        max_retries: int = DEFAULT_MAX_RETRIES,
        task_timeout_seconds: float = DEFAULT_TASK_TIMEOUT_SECONDS,
    ) -> None:
        self._registry = agent_registry
        self._max_retries = max_retries
        self._task_timeout_seconds = task_timeout_seconds

    async def run(self, objective: str, graph: TaskGraph) -> OrchestrationResult:
        graph.topological_order()  # fail fast if the graph is malformed
        start = time.monotonic()
        timeline: list[TaskExecutionRecord] = []

        while not graph.is_complete():
            graph.mark_blocked_tasks()
            ready = graph.ready_tasks()
            if not ready:
                break  # nothing runnable and not complete: shouldn't happen, guarded below

            records = await asyncio.gather(
                *(self._run_task(objective, task, graph) for task in ready)
            )
            timeline.extend(records)

        graph.mark_blocked_tasks()
        _skip_stuck_tasks(graph)

        return _aggregate(objective, graph, timeline, time.monotonic() - start)

    async def _run_task(self, objective: str, task: Task, graph: TaskGraph) -> TaskExecutionRecord:
        task.status = TaskStatus.RUNNING
        agent = self._registry.select(task.assigned_agent)
        prompt = _build_task_prompt(objective, task, graph)

        start = time.monotonic()
        attempts = 0
        last_error: str | None = None
        last_result: AgentResult | None = None

        while attempts <= self._max_retries:
            attempts += 1
            task.retry_count = attempts - 1
            try:
                result = await asyncio.wait_for(
                    agent.run(prompt), timeout=self._task_timeout_seconds
                )
            except TimeoutError:
                last_error = f"Task '{task.title}' timed out after {self._task_timeout_seconds}s"
                continue
            except Exception as exc:  # last-resort safety net: a single task can't crash the run
                last_error = str(exc)
                continue

            last_result = result
            if result.success:
                break
            last_error = result.error or "Agent did not produce a final answer"

        duration = time.monotonic() - start
        if last_result is not None and last_result.success:
            task.status = TaskStatus.COMPLETED
            task.result = last_result.final_answer
            task.completed_at = datetime.now(UTC)
            return TaskExecutionRecord(
                task_id=task.id,
                task_title=task.title,
                agent_capability=agent.capability,
                success=True,
                attempts=attempts,
                tool_calls=_count_tool_calls(last_result),
                memory_retrievals=1,
                duration_seconds=duration,
            )

        task.status = TaskStatus.FAILED
        task.result = None
        return TaskExecutionRecord(
            task_id=task.id,
            task_title=task.title,
            agent_capability=agent.capability,
            success=False,
            attempts=attempts,
            tool_calls=_count_tool_calls(last_result) if last_result else 0,
            memory_retrievals=1,
            duration_seconds=duration,
            error=last_error,
        )


def _build_task_prompt(objective: str, task: Task, graph: TaskGraph) -> str:
    """Only the parent objective, this task's own description, and *its own
    dependencies'* completed outputs — never the whole graph's history, per
    "avoid passing unnecessary context."
    """
    lines = [f"Overall objective: {objective}", f"Your task: {task.title}", task.description]

    completed_deps = [
        dep
        for dep in graph.dependencies_of(task.id)
        if dep.status == TaskStatus.COMPLETED and dep.result
    ]
    if completed_deps:
        lines.append("Relevant results from completed prerequisite tasks:")
        lines.extend(f"- {dep.title}: {dep.result}" for dep in completed_deps)

    return "\n\n".join(lines)


def _count_tool_calls(result: AgentResult) -> int:
    return sum(1 for step in result.reasoning_steps if step.tool_name)


def _skip_stuck_tasks(graph: TaskGraph) -> None:
    """Defensive cleanup: guarantees `graph.is_complete()` after `run()` even if
    something stayed PENDING/READY despite never becoming runnable or blocked
    (shouldn't happen given correct dependency resolution, but `is_complete()`
    must never be a lie).
    """
    for task in graph.all_tasks():
        if task.status in (TaskStatus.PENDING, TaskStatus.READY):
            task.status = TaskStatus.SKIPPED


def _aggregate(
    objective: str, graph: TaskGraph, timeline: list[TaskExecutionRecord], elapsed: float
) -> OrchestrationResult:
    completed = graph.completed_tasks()
    failed = graph.failed_tasks()
    skipped = [t for t in graph.all_tasks() if t.status in (TaskStatus.SKIPPED, TaskStatus.BLOCKED)]

    sinks = [t for t in completed if not graph.dependents_of(t.id)]
    final_answer = "\n\n".join(t.result for t in sinks if t.result)

    return OrchestrationResult(
        objective=objective,
        final_answer=final_answer or "No tasks completed successfully.",
        completed_tasks=completed,
        failed_tasks=failed,
        skipped_tasks=skipped,
        timeline=timeline,
        total_duration_seconds=elapsed,
    )
