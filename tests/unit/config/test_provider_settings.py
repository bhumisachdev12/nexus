from nexus.config.settings import Settings


def test_parsed_fallback_chain_splits_and_strips_the_configured_string() -> None:
    settings = Settings(fallback_chain=" ollama , openai ,anthropic")

    assert settings.parsed_fallback_chain() == ["ollama", "openai", "anthropic"]


def test_parsed_fallback_chain_falls_back_to_primary_and_secondary() -> None:
    settings = Settings(primary_provider="ollama", secondary_provider="openai")

    assert settings.parsed_fallback_chain() == ["ollama", "openai"]


def test_parsed_fallback_chain_skips_unset_primary_or_secondary() -> None:
    settings = Settings(primary_provider="ollama", secondary_provider="")

    assert settings.parsed_fallback_chain() == ["ollama"]


def test_parsed_fallback_chain_prefers_explicit_chain_over_primary_secondary() -> None:
    settings = Settings(
        fallback_chain="anthropic", primary_provider="ollama", secondary_provider="openai"
    )

    assert settings.parsed_fallback_chain() == ["anthropic"]


def test_parsed_fallback_chain_is_empty_when_nothing_configured() -> None:
    settings = Settings()

    assert settings.parsed_fallback_chain() == []


def test_default_routing_settings() -> None:
    settings = Settings()

    assert settings.default_provider == "ollama"
    assert settings.routing_strategy == "default_provider"
    assert settings.allow_cloud is True
    assert settings.local_only is False
