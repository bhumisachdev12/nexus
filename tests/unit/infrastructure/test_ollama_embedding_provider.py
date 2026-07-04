import json

import httpx
import pytest

from nexus.core.exceptions import EmbeddingProviderError
from nexus.infrastructure.embeddings.ollama_embedding_provider import OllamaEmbeddingProvider


@pytest.mark.asyncio
async def test_embed_returns_single_vector() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/embed"
        body = json.loads(request.content)
        assert body == {"model": "nomic-embed-text", "input": ["hello"]}
        return httpx.Response(200, json={"embeddings": [[0.1, 0.2, 0.3]]})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OllamaEmbeddingProvider(
        base_url="http://localhost:11434", model="nomic-embed-text", client=client
    )

    embedding = await provider.embed("hello")

    assert embedding == [0.1, 0.2, 0.3]


@pytest.mark.asyncio
async def test_embed_batch_returns_one_vector_per_input() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body["input"] == ["a", "b"]
        return httpx.Response(200, json={"embeddings": [[1.0], [2.0]]})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OllamaEmbeddingProvider(
        base_url="http://localhost:11434", model="nomic-embed-text", client=client
    )

    embeddings = await provider.embed_batch(["a", "b"])

    assert embeddings == [[1.0], [2.0]]


@pytest.mark.asyncio
async def test_embed_raises_embedding_provider_error_when_unreachable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OllamaEmbeddingProvider(
        base_url="http://localhost:11434", model="nomic-embed-text", client=client
    )

    with pytest.raises(EmbeddingProviderError):
        await provider.embed("hello")


def test_exposes_configured_model_name() -> None:
    provider = OllamaEmbeddingProvider(base_url="http://localhost:11434", model="nomic-embed-text")

    assert provider.model_name == "nomic-embed-text"
