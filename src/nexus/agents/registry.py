from typing import Protocol
from uuid import UUID

from nexus.core.entities.agent import AgentResult

DEFAULT_CAPABILITY = "general"


class SpecializedAgent(Protocol):
    """What `AgentRegistry`/`Orchestrator` need from any agent — nothing more.

    `GeneralAgent`/`ResearchAgent`/`CodingAgent` all satisfy this by
    composing a `ReActAgent` internally (see `agents/general_agent.py` etc.);
    a future specialized agent just needs a `capability` label and a `run()`,
    however it's implemented underneath.
    """

    capability: str

    async def run(self, prompt: str, *, conversation_id: UUID | None = None) -> AgentResult: ...


class NoDefaultAgentError(Exception):
    def __init__(self, capability: str) -> None:
        super().__init__(f"No fallback agent registered under capability {capability!r}")


class AgentRegistry:
    """Registration and capability-matched lookup for specialized agents.

    `select()` is what `Orchestrator` uses: it never fails outright — an
    unmatched capability falls back to whatever's registered as
    `DEFAULT_CAPABILITY` ("general"), which must be registered for the
    registry to be usable at all.
    """

    def __init__(self) -> None:
        self._agents: dict[str, SpecializedAgent] = {}

    def register(self, agent: SpecializedAgent) -> None:
        self._agents[agent.capability] = agent

    def get(self, capability: str) -> SpecializedAgent:
        return self._agents[capability]

    def select(self, capability: str | None) -> SpecializedAgent:
        """Capability matching with fallback to the default (general) agent."""
        if capability is not None and capability in self._agents:
            return self._agents[capability]
        if DEFAULT_CAPABILITY not in self._agents:
            raise NoDefaultAgentError(DEFAULT_CAPABILITY)
        return self._agents[DEFAULT_CAPABILITY]

    def list_capabilities(self) -> list[str]:
        return list(self._agents.keys())
