import pytest
from httpx import ASGITransport, AsyncClient

from nexus.application.llm.provider_registry import ProviderRegistry
from nexus.core.entities.provider import CostTier, LatencyTier, ProviderInfo, ProviderType
from nexus.interfaces.api.v1 import deps
from nexus.main import app
from tests.fakes.llm_provider import FakeLLMProvider


@pytest.fixture
def registry():
    reg = ProviderRegistry()
    reg.register(
        FakeLLMProvider(model_name="llama3.2"),
        ProviderInfo(
            name="ollama",
            provider_type=ProviderType.OLLAMA,
            supported_models=["llama3.2"],
            priority=10,
            cost_tier=CostTier.FREE,
            latency_tier=LatencyTier.LOW,
            is_local=True,
        ),
    )
    app.dependency_overrides[deps.get_provider_registry] = lambda: reg
    app.dependency_overrides[deps.get_llm_provider] = lambda: reg.get("ollama")
    yield reg
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_get_providers_lists_registered_providers(registry) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/providers")

    assert response.status_code == 200
    body = response.json()
    assert len(body["providers"]) == 1
    provider = body["providers"][0]
    assert provider["name"] == "ollama"
    assert provider["is_local"] is True
    assert provider["healthy"] is True
    assert provider["cost_tier"] == "free"
    assert provider["latency_tier"] == "low"


@pytest.mark.asyncio
async def test_get_providers_includes_routing_config(registry) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/providers")

    routing = response.json()["routing"]
    assert routing["current_model"] == "llama3.2"
    assert "routing_strategy" in routing
    assert "default_provider" in routing


@pytest.mark.asyncio
async def test_get_providers_reflects_metrics_after_recorded_activity(registry) -> None:
    registry.record_success("ollama", 0.25)
    registry.record_failure("ollama")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/providers")

    provider = response.json()["providers"][0]
    assert provider["total_requests"] == 2
    assert provider["successful_requests"] == 1
    assert provider["failed_requests"] == 1
