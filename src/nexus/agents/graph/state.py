import operator
from typing import Annotated, TypedDict
from uuid import UUID

from nexus.application.memory.ranking import RankedMemory
from nexus.core.entities.agent import ReasoningStep
from nexus.core.entities.conversation import Message
from nexus.core.entities.tool import ToolExecutionResult


class AgentState(TypedDict):
    """The state LangGraph threads through every node of the ReAct graph.

    Fields using `Annotated[..., operator.add]` accumulate across
    iterations (each node returns just the new item(s) to append, and
    LangGraph concatenates); plain fields are overwritten by whichever
    node last returned them, which is what we want for scalars like
    `iteration_count` and `final_answer`.
    """

    task: str
    conversation_id: UUID | None
    conversation: list[Message]
    working_memory: Annotated[list[str], operator.add]
    retrieved_memories: list[RankedMemory]
    tool_history: Annotated[list[ToolExecutionResult], operator.add]
    observations: Annotated[list[str], operator.add]
    reasoning_steps: Annotated[list[ReasoningStep], operator.add]
    iteration_count: int
    max_iterations: int
    final_answer: str | None
