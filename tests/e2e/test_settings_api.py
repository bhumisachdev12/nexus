import pytest
from httpx import ASGITransport, AsyncClient

from nexus.config.settings import Settings
from nexus.interfaces.api.v1 import deps
from nexus.main import app


@pytest.fixture
def custom_settings():
    settings = Settings(
        default_provider="openai", routing_strategy="lowest_cost", chunk_size=500
    )
    app.dependency_overrides[deps.get_settings_dep] = lambda: settings
    yield settings
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_get_settings_reflects_configured_values(custom_settings) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/settings")

    assert response.status_code == 200
    body = response.json()
    assert body["default_provider"] == "openai"
    assert body["routing_strategy"] == "lowest_cost"
    assert body["chunk_size"] == 500


@pytest.mark.asyncio
async def test_get_settings_never_exposes_api_keys(custom_settings) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/settings")

    body = response.json()
    assert "openai_api_key" not in body
    assert "anthropic_api_key" not in body
    assert "database_url" not in body
