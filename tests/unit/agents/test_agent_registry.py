import pytest

from nexus.agents.registry import AgentRegistry, NoDefaultAgentError


class _FakeAgent:
    def __init__(self, capability: str) -> None:
        self.capability = capability

    async def run(self, prompt, *, conversation_id=None):
        raise NotImplementedError


def test_register_and_get() -> None:
    registry = AgentRegistry()
    agent = _FakeAgent("research")

    registry.register(agent)

    assert registry.get("research") is agent


def test_select_matches_by_capability() -> None:
    registry = AgentRegistry()
    general = _FakeAgent("general")
    research = _FakeAgent("research")
    registry.register(general)
    registry.register(research)

    assert registry.select("research") is research


def test_select_falls_back_to_general_for_unknown_capability() -> None:
    registry = AgentRegistry()
    general = _FakeAgent("general")
    registry.register(general)

    assert registry.select("nonexistent-capability") is general


def test_select_falls_back_to_general_when_capability_is_none() -> None:
    registry = AgentRegistry()
    general = _FakeAgent("general")
    registry.register(general)

    assert registry.select(None) is general


def test_select_raises_when_no_default_agent_registered() -> None:
    registry = AgentRegistry()
    registry.register(_FakeAgent("research"))

    with pytest.raises(NoDefaultAgentError):
        registry.select("unknown")


def test_list_capabilities() -> None:
    registry = AgentRegistry()
    registry.register(_FakeAgent("general"))
    registry.register(_FakeAgent("coding"))

    assert set(registry.list_capabilities()) == {"general", "coding"}
