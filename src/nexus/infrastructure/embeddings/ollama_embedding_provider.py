import httpx

from nexus.core.exceptions import EmbeddingProviderError


class OllamaEmbeddingProvider:
    """EmbeddingProvider implementation backed by a local Ollama server.

    Implements `core.ports.embedding_provider.EmbeddingProvider`
    structurally. Uses Ollama's batch-capable `/api/embed` endpoint for
    both single and batch embedding so there's one request path to
    maintain.
    """

    def __init__(
        self,
        base_url: str,
        model: str,
        client: httpx.AsyncClient | None = None,
        timeout: float = 60.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self.model_name = model
        self._client = client or httpx.AsyncClient(timeout=timeout)

    async def embed(self, text: str) -> list[float]:
        embeddings = await self._request_embeddings([text])
        return embeddings[0]

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return await self._request_embeddings(texts)

    async def _request_embeddings(self, texts: list[str]) -> list[list[float]]:
        try:
            response = await self._client.post(
                f"{self._base_url}/api/embed",
                json={"model": self.model_name, "input": texts},
            )
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPError as exc:
            raise EmbeddingProviderError(f"Ollama embedding request failed: {exc}") from exc

        return data["embeddings"]
