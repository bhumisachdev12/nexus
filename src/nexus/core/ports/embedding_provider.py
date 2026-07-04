from typing import Protocol


class EmbeddingProvider(Protocol):
    """Turns text into vectors, independent of any specific embedding model.

    Kept separate from `LLMProvider` — a deployment may reasonably want a
    small local embedding model even while using a larger/remote chat
    model, so the two are configured and swapped independently.
    """

    model_name: str

    async def embed(self, text: str) -> list[float]: ...

    async def embed_batch(self, texts: list[str]) -> list[list[float]]: ...
