from dataclasses import dataclass
from typing import Any


@dataclass
class ReasoningStep:
    """One think-cycle's decision: what the agent reasoned and, if anything, what it chose to do."""

    thought: str
    tool_name: str | None = None
    tool_arguments: dict[str, Any] | None = None


@dataclass
class AgentResult:
    """What `BaseAgent.run()` returns — a structured, provider-agnostic outcome."""

    success: bool
    final_answer: str | None
    reasoning_steps: list[ReasoningStep]
    iterations: int
    error: str | None = None
