import pytest

from nexus.application.llm.provider_registry import ProviderRegistry
from nexus.core.entities.provider import ProviderInfo, ProviderType
from nexus.core.exceptions import ProviderNotFoundError
from tests.fakes.llm_provider import FakeLLMProvider


def _info(name: str = "ollama", **overrides) -> ProviderInfo:
    defaults = {"name": name, "provider_type": ProviderType.OLLAMA}
    defaults.update(overrides)
    return ProviderInfo(**defaults)


def test_register_then_get_returns_the_same_provider() -> None:
    registry = ProviderRegistry()
    provider = FakeLLMProvider()

    registry.register(provider, _info())

    assert registry.get("ollama") is provider


def test_get_info_returns_registered_metadata() -> None:
    registry = ProviderRegistry()
    info = _info(priority=5)

    registry.register(FakeLLMProvider(), info)

    assert registry.get_info("ollama") is info


def test_get_unknown_provider_raises() -> None:
    registry = ProviderRegistry()

    with pytest.raises(ProviderNotFoundError):
        registry.get("nonexistent")


def test_get_info_unknown_provider_raises() -> None:
    registry = ProviderRegistry()

    with pytest.raises(ProviderNotFoundError):
        registry.get_info("nonexistent")


def test_unregister_removes_provider_and_info() -> None:
    registry = ProviderRegistry()
    registry.register(FakeLLMProvider(), _info())

    registry.unregister("ollama")

    with pytest.raises(ProviderNotFoundError):
        registry.get("ollama")
    with pytest.raises(ProviderNotFoundError):
        registry.get_info("ollama")


def test_unregister_unknown_provider_is_a_no_op() -> None:
    registry = ProviderRegistry()

    registry.unregister("never-registered")  # should not raise


def test_list_providers_returns_every_registered_info() -> None:
    registry = ProviderRegistry()
    registry.register(FakeLLMProvider(), _info("ollama"))
    registry.register(FakeLLMProvider(), _info("openai", provider_type=ProviderType.OPENAI))

    names = {info.name for info in registry.list_providers()}

    assert names == {"ollama", "openai"}


def test_list_statuses_includes_metrics_and_healthy_flag() -> None:
    registry = ProviderRegistry()
    registry.register(FakeLLMProvider(), _info())

    statuses = registry.list_statuses()

    assert len(statuses) == 1
    assert statuses[0].info.name == "ollama"
    assert statuses[0].healthy is True
    assert statuses[0].metrics.total_requests == 0


def test_record_success_and_failure_delegate_to_the_health_monitor() -> None:
    registry = ProviderRegistry()
    registry.register(FakeLLMProvider(), _info())

    registry.record_success("ollama", 0.1)
    registry.record_failure("ollama")

    metrics = registry.list_statuses()[0].metrics
    assert metrics.successful_requests == 1
    assert metrics.failed_requests == 1


def test_is_healthy_reflects_the_health_monitor() -> None:
    registry = ProviderRegistry()
    registry.register(FakeLLMProvider(), _info())

    for _ in range(3):
        registry.record_failure("ollama")

    assert registry.is_healthy("ollama") is False
