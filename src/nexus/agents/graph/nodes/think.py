import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from nexus.agents.graph.state import AgentState
from nexus.application.memory.ranking import RankedMemory
from nexus.core.entities.agent import ReasoningStep
from nexus.core.entities.conversation import Message, Role
from nexus.core.entities.tool import ToolSpec
from nexus.core.ports.llm_provider import LLMProvider

_JSON_BLOCK = re.compile(r"\{.*\}", re.DOTALL)


@dataclass
class ThinkDecision:
    thought: str
    action: str | None
    action_input: dict[str, Any] | None
    final_answer: str | None


async def think_node(
    state: AgentState,
    *,
    llm_provider: LLMProvider,
    prompt_template: str,
    tool_specs: list[ToolSpec],
) -> dict[str, Any]:
    """Ask the model what to do next — the only place an LLM call happens in this graph.

    Prompt construction and response parsing are plain Nexus code; LangGraph
    never sees any of this, it only sees the dict this function returns.
    """
    prompt = _build_prompt(prompt_template, state, tool_specs)
    reply = await llm_provider.chat([_as_message(prompt)])
    decision = _parse_decision(reply)

    update: dict[str, Any] = {
        "reasoning_steps": [
            ReasoningStep(
                thought=decision.thought,
                tool_name=decision.action,
                tool_arguments=decision.action_input,
            )
        ],
        "iteration_count": state["iteration_count"] + 1,
    }
    if decision.final_answer is not None:
        update["final_answer"] = decision.final_answer
    return update


def _as_message(content: str) -> Message:
    return Message(
        id=uuid4(),
        conversation_id=uuid4(),
        role=Role.USER,
        content=content,
        created_at=datetime.now(UTC),
    )


def _parse_decision(raw_text: str) -> ThinkDecision:
    match = _JSON_BLOCK.search(raw_text)
    json_text = match.group(0) if match else raw_text
    try:
        data = json.loads(json_text)
    except json.JSONDecodeError:
        # Inconclusive response: no action, no final answer. `route_after_think`
        # sends the agent back to "think" for another attempt (still counted
        # against `max_iterations`, so a persistently broken model can't loop forever).
        return ThinkDecision(
            thought=raw_text.strip(), action=None, action_input=None, final_answer=None
        )

    return ThinkDecision(
        thought=data.get("thought", ""),
        action=data.get("action"),
        action_input=data.get("action_input"),
        final_answer=data.get("final_answer"),
    )


def _build_prompt(template: str, state: AgentState, tool_specs: list[ToolSpec]) -> str:
    return (
        template.replace("$$TASK$$", state["task"])
        .replace("$$TOOLS$$", _format_tools(tool_specs))
        .replace("$$MEMORIES$$", _format_memories(state["retrieved_memories"]))
        .replace("$$CONVERSATION$$", _format_conversation(state["conversation"]))
        .replace("$$REASONING_STEPS$$", _format_reasoning_steps(state["reasoning_steps"]))
        .replace("$$OBSERVATIONS$$", _format_observations(state["observations"]))
    )


def _format_tools(tool_specs: list[ToolSpec]) -> str:
    if not tool_specs:
        return "(no tools available)"
    return "\n".join(
        f"- {spec.name}: {spec.description} (parameters: {spec.parameters_schema})"
        for spec in tool_specs
    )


def _format_memories(memories: list[RankedMemory]) -> str:
    if not memories:
        return "(none)"
    return "\n".join(f"- {memory.record.content}" for memory in memories)


def _format_conversation(conversation: list[Message]) -> str:
    if not conversation:
        return "(none)"
    return "\n".join(f"{message.role.value}: {message.content}" for message in conversation)


def _format_reasoning_steps(steps: list[ReasoningStep]) -> str:
    if not steps:
        return "(none yet)"
    lines = []
    for i, step in enumerate(steps, start=1):
        line = f"{i}. {step.thought}"
        if step.tool_name:
            line += f" [called {step.tool_name}({step.tool_arguments})]"
        lines.append(line)
    return "\n".join(lines)


def _format_observations(observations: list[str]) -> str:
    if not observations:
        return "(none yet)"
    return "\n".join(f"- {observation}" for observation in observations)
