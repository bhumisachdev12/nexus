class FakeEmbeddingProvider:
    """EmbeddingProvider stub with deterministic, test-assigned vectors."""

    def __init__(
        self,
        vectors: dict[str, list[float]] | None = None,
        default: list[float] | None = None,
        model_name: str = "fake-embedding-model",
    ) -> None:
        self._vectors = vectors or {}
        self._default = default or [0.0, 0.0]
        self.model_name = model_name

    async def embed(self, text: str) -> list[float]:
        return self._vectors.get(text, self._default)

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [await self.embed(text) for text in texts]
