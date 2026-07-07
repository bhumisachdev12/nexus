from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import UUID


class TaskStatus(StrEnum):
    PENDING = "pending"
    """Created, but its dependencies haven't all completed yet."""
    READY = "ready"
    """Dependencies satisfied; eligible for dispatch. Reserved for future use —
    today `TaskGraph.ready_tasks()` computes readiness from PENDING tasks
    directly rather than requiring an explicit PENDING -> READY transition."""
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"
    """A dependency FAILED (or is itself BLOCKED/SKIPPED) — can never run."""
    SKIPPED = "skipped"
    """Deliberately not run (e.g. still stuck with no path to READY once
    orchestration ends) — distinct from BLOCKED, which specifically means
    "a dependency failed"."""


@dataclass
class Task:
    id: UUID
    title: str
    description: str
    objective: str
    """The parent objective this task serves — how a task remembers *why* it exists."""
    status: TaskStatus = TaskStatus.PENDING
    priority: int = 0
    assigned_agent: str | None = None
    """An agent capability name (e.g. "research", "coding", "general"), matched
    against `AgentRegistry` — not a specific agent instance."""
    dependencies: list[UUID] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
    retry_count: int = 0
    result: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
