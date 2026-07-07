from nexus.application.llm.router import LLMRouter
from nexus.config.container import build_container
from nexus.config.settings import Settings
from nexus.infrastructure.llm.anthropic_provider import AnthropicProvider
from nexus.infrastructure.llm.ollama_provider import OllamaProvider
from nexus.infrastructure.llm.openai_provider import OpenAIProvider
from nexus.infrastructure.llm.provider_factory import build_provider_registry


def test_ollama_is_always_registered() -> None:
    registry = build_provider_registry(Settings())

    assert registry.get_info("ollama").is_local is True
    assert isinstance(registry.get("ollama"), OllamaProvider)


def test_openai_and_anthropic_are_not_registered_without_api_keys() -> None:
    registry = build_provider_registry(Settings())

    assert {info.name for info in registry.list_providers()} == {"ollama"}


def test_openai_registers_when_its_api_key_is_configured() -> None:
    registry = build_provider_registry(Settings(openai_api_key="sk-test"))

    assert isinstance(registry.get("openai"), OpenAIProvider)
    assert registry.get_info("openai").is_local is False


def test_anthropic_registers_when_its_api_key_is_configured() -> None:
    registry = build_provider_registry(Settings(anthropic_api_key="sk-ant-test"))

    assert isinstance(registry.get("anthropic"), AnthropicProvider)
    assert registry.get_info("anthropic").is_local is False


def test_both_cloud_providers_register_together() -> None:
    registry = build_provider_registry(
        Settings(openai_api_key="sk-test", anthropic_api_key="sk-ant-test")
    )

    assert {info.name for info in registry.list_providers()} == {
        "ollama",
        "openai",
        "anthropic",
    }


def test_container_wires_the_router_as_the_llm_dependency() -> None:
    container = build_container(Settings(database_url="sqlite+aiosqlite:///:memory:"))

    assert isinstance(container.llm_router, LLMRouter)
    assert container.provider_registry.get_info("ollama") is not None


def test_container_passes_the_router_not_a_raw_provider_to_agents_and_planner() -> None:
    container = build_container(Settings(database_url="sqlite+aiosqlite:///:memory:"))

    assert container.planner._llm_provider is container.llm_router


def test_router_satisfies_the_llm_provider_shape() -> None:
    """Structural check that `LLMRouter` is a drop-in `LLMProvider` — has every
    attribute/method the Protocol requires, so nothing downstream needs to
    special-case it.
    """
    container = build_container(Settings(database_url="sqlite+aiosqlite:///:memory:"))
    router = container.llm_router

    assert isinstance(router.model_name, str)
    assert callable(router.chat)
    assert callable(router.stream_chat)
    assert callable(router.health)


def test_local_only_setting_is_threaded_into_the_router() -> None:
    container = build_container(
        Settings(database_url="sqlite+aiosqlite:///:memory:", local_only=True)
    )

    assert container.llm_router._local_only is True


def test_allow_cloud_false_has_the_same_effect_as_local_only() -> None:
    container = build_container(
        Settings(database_url="sqlite+aiosqlite:///:memory:", allow_cloud=False)
    )

    assert container.llm_router._local_only is True
