import json
from pathlib import Path

import pytest

from nexus.agents.planner import Planner, PlanningError
from nexus.infrastructure.prompts.file_prompt_loader import FilePromptLoader
from tests.fakes.scripted_llm_provider import ScriptedLLMProvider

REPO_PROMPTS_DIR = str(Path(__file__).resolve().parents[3] / "prompts")


def _plan_reply(tasks: list[dict]) -> str:
    return json.dumps(tasks)


def _planner(reply: str) -> Planner:
    return Planner(ScriptedLLMProvider(replies=[reply]), FilePromptLoader(REPO_PROMPTS_DIR))


@pytest.mark.asyncio
async def test_plan_builds_a_task_graph_with_resolved_dependencies() -> None:
    reply = _plan_reply(
        [
            {
                "title": "Research",
                "description": "Find options",
                "agent_type": "research",
                "depends_on": [],
            },
            {
                "title": "Compare",
                "description": "Compare them",
                "agent_type": "research",
                "depends_on": [0],
            },
            {
                "title": "Recommend",
                "description": "Write recommendation",
                "agent_type": "general",
                "depends_on": [1],
            },
        ]
    )

    graph = await _planner(reply).plan("Research and recommend a vector database")

    ordered = graph.topological_order()
    assert [t.title for t in ordered] == ["Research", "Compare", "Recommend"]
    assert ordered[1].dependencies == [ordered[0].id]
    assert ordered[2].dependencies == [ordered[1].id]
    assert ordered[0].assigned_agent == "research"
    assert ordered[2].assigned_agent == "general"
    assert all(t.objective == "Research and recommend a vector database" for t in ordered)


@pytest.mark.asyncio
async def test_plan_strips_markdown_code_fences() -> None:
    tasks = [{"title": "Only task", "description": "d", "agent_type": "general", "depends_on": []}]
    reply = f"```json\n{json.dumps(tasks)}\n```"

    graph = await _planner(reply).plan("do a thing")

    assert len(graph.all_tasks()) == 1


@pytest.mark.asyncio
async def test_plan_defaults_unknown_agent_type_to_general() -> None:
    reply = _plan_reply(
        [{"title": "T", "description": "d", "agent_type": "not-a-real-type", "depends_on": []}]
    )

    graph = await _planner(reply).plan("objective")

    assert graph.all_tasks()[0].assigned_agent == "general"


@pytest.mark.asyncio
async def test_plan_raises_on_invalid_json() -> None:
    with pytest.raises(PlanningError):
        await _planner("not json").plan("objective")


@pytest.mark.asyncio
async def test_plan_raises_on_empty_list() -> None:
    with pytest.raises(PlanningError):
        await _planner("[]").plan("objective")


@pytest.mark.asyncio
async def test_plan_raises_on_forward_reference_dependency() -> None:
    reply = _plan_reply(
        [
            {"title": "A", "description": "d", "agent_type": "general", "depends_on": [1]},
            {"title": "B", "description": "d", "agent_type": "general", "depends_on": []},
        ]
    )

    with pytest.raises(PlanningError):
        await _planner(reply).plan("objective")


@pytest.mark.asyncio
async def test_plan_raises_on_self_reference_dependency() -> None:
    reply = _plan_reply(
        [{"title": "A", "description": "d", "agent_type": "general", "depends_on": [0]}]
    )

    with pytest.raises(PlanningError):
        await _planner(reply).plan("objective")
