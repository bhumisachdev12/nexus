import json
import re
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from nexus.agents.task_graph import TaskGraph
from nexus.core.entities.conversation import Message, Role
from nexus.core.entities.task import Task
from nexus.core.ports.llm_provider import LLMProvider
from nexus.core.ports.prompt_loader import PromptLoader

PLANNER_PROMPT_NAME = "agents/planner_system.md"
_JSON_ARRAY = re.compile(r"\[.*\]", re.DOTALL)
_VALID_AGENT_TYPES = frozenset({"general", "research", "coding"})


class PlanningError(Exception):
    """Raised when the planner's LLM response can't be turned into a valid TaskGraph."""


class Planner:
    """Decomposes an objective into a `TaskGraph` of atomic tasks — plans, never executes.

    Only ever calls the LLM to reason about decomposition (the same kind of
    call `think_node` makes) and builds a `TaskGraph` from the result. It
    has no `ToolExecutor`, no `MemoryManager`, no MCP dependency at all —
    there's structurally nothing here that could execute work.
    """

    def __init__(self, llm_provider: LLMProvider, prompt_loader: PromptLoader) -> None:
        self._llm_provider = llm_provider
        self._prompt_template = prompt_loader.load(PLANNER_PROMPT_NAME)

    async def plan(self, objective: str) -> TaskGraph:
        prompt = self._prompt_template.replace("$$OBJECTIVE$$", objective)
        reply = await self._llm_provider.chat([_as_message(prompt)])
        tasks = _parse_tasks(reply, objective)

        graph = TaskGraph()
        for task in tasks:
            graph.add_task(task)
        return graph


def _as_message(content: str) -> Message:
    return Message(
        id=uuid4(),
        conversation_id=uuid4(),
        role=Role.USER,
        content=content,
        created_at=datetime.now(UTC),
    )


def _parse_tasks(raw_text: str, objective: str) -> list[Task]:
    match = _JSON_ARRAY.search(raw_text)
    json_text = match.group(0) if match else raw_text
    try:
        items = json.loads(json_text)
    except json.JSONDecodeError as exc:
        raise PlanningError(f"Planner produced invalid JSON: {exc}") from exc

    if not isinstance(items, list) or not items:
        raise PlanningError("Planner produced an empty or non-list plan")

    tasks: list[Task] = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise PlanningError(f"Task {index} is not a JSON object")
        dependencies = _resolve_dependencies(item.get("depends_on", []), index, tasks)
        agent_type = item.get("agent_type", "general")
        if agent_type not in _VALID_AGENT_TYPES:
            agent_type = "general"

        tasks.append(
            Task(
                id=uuid4(),
                title=item.get("title") or f"Task {index}",
                description=item.get("description", ""),
                objective=objective,
                assigned_agent=agent_type,
                dependencies=dependencies,
            )
        )
    return tasks


def _resolve_dependencies(raw_indices: Any, index: int, tasks: list[Task]) -> list[Any]:
    if not isinstance(raw_indices, list):
        raise PlanningError(f"Task {index} has a non-list 'depends_on'")

    resolved = []
    for dep_index in raw_indices:
        if not isinstance(dep_index, int) or not (0 <= dep_index < index):
            raise PlanningError(f"Task {index} has an invalid dependency index: {dep_index!r}")
        resolved.append(tasks[dep_index].id)
    return resolved
