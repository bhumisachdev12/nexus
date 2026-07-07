from typing import Any

from nexus.agents.orchestrator import OrchestrationResult, Orchestrator, TaskExecutionRecord
from nexus.agents.planner import Planner
from nexus.application.jobs.handler_registry import JobHandler
from nexus.core.entities.task import Task
from nexus.core.exceptions import JobValidationError

ORCHESTRATION_JOB_TYPE = "orchestration"


def make_orchestration_handler(planner: Planner, orchestrator: Orchestrator) -> JobHandler:
    """Thin adapter: payload in, `Planner.plan()` + `Orchestrator.run()` result out.

    Lives in `agents/`, not `application/jobs/`, because it depends on
    `Planner`/`Orchestrator` — `agents/` sits above `application/` in this
    codebase's layering, so `application/jobs/handlers.py` (which only
    needs `DocumentIngestionService`) must not import from here.
    """

    async def handler(payload: dict[str, Any]) -> dict[str, Any]:
        objective = payload.get("objective")
        if not objective:
            raise JobValidationError("orchestration job payload requires an 'objective'")

        graph = await planner.plan(objective)
        result = await orchestrator.run(objective, graph)
        return _result_to_dict(result)

    return handler


def _result_to_dict(result: OrchestrationResult) -> dict[str, Any]:
    """Counts (`completed_tasks`/etc as ints) are kept for existing callers;
    `tasks`/`timeline` are additive — the Agent Playground UI (Phase 10)
    needs the full per-task detail the counts alone discard (title,
    dependencies, result, per-task duration) to render a DAG.
    """
    all_tasks = [
        *((t, "completed") for t in result.completed_tasks),
        *((t, "failed") for t in result.failed_tasks),
        *((t, "skipped") for t in result.skipped_tasks),
    ]
    return {
        "objective": result.objective,
        "final_answer": result.final_answer,
        "completed_tasks": len(result.completed_tasks),
        "failed_tasks": len(result.failed_tasks),
        "skipped_tasks": len(result.skipped_tasks),
        "total_duration_seconds": result.total_duration_seconds,
        "tasks": [_task_to_dict(task, status) for task, status in all_tasks],
        "timeline": [_record_to_dict(record) for record in result.timeline],
    }


def _task_to_dict(task: Task, status: str) -> dict[str, Any]:
    return {
        "id": str(task.id),
        "title": task.title,
        "description": task.description,
        "status": status,
        "assigned_agent": task.assigned_agent,
        "dependencies": [str(dep) for dep in task.dependencies],
        "result": task.result,
        "retry_count": task.retry_count,
    }


def _record_to_dict(record: TaskExecutionRecord) -> dict[str, Any]:
    return {
        "task_id": str(record.task_id),
        "task_title": record.task_title,
        "agent_capability": record.agent_capability,
        "success": record.success,
        "attempts": record.attempts,
        "tool_calls": record.tool_calls,
        "memory_retrievals": record.memory_retrievals,
        "duration_seconds": record.duration_seconds,
        "error": record.error,
    }
