import json
from collections.abc import AsyncIterator

import httpx

from nexus.core.entities.conversation import Message
from nexus.core.exceptions import LLMProviderError


class OllamaProvider:
    """LLMProvider implementation backed by a local Ollama server.

    Implements `core.ports.llm_provider.LLMProvider` structurally (Protocol,
    no inheritance) — nothing outside this module knows about Ollama's
    request/response shape. Any transport failure (connection refused,
    timeout, non-2xx status) is translated to `LLMProviderError` so callers
    only ever need to handle one, provider-agnostic error type.
    """

    def __init__(
        self,
        base_url: str,
        model: str,
        client: httpx.AsyncClient | None = None,
        timeout: float = 120.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._client = client or httpx.AsyncClient(timeout=timeout)

    async def chat(self, messages: list[Message]) -> str:
        try:
            response = await self._client.post(
                f"{self._base_url}/api/chat",
                json=self._build_payload(messages, stream=False),
            )
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPError as exc:
            raise LLMProviderError(f"Ollama request failed: {exc}") from exc

        return data["message"]["content"]

    async def stream_chat(self, messages: list[Message]) -> AsyncIterator[str]:
        try:
            async with self._client.stream(
                "POST",
                f"{self._base_url}/api/chat",
                json=self._build_payload(messages, stream=True),
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line:
                        continue
                    chunk = json.loads(line)
                    content = chunk.get("message", {}).get("content", "")
                    if content:
                        yield content
                    if chunk.get("done"):
                        break
        except httpx.HTTPError as exc:
            raise LLMProviderError(f"Ollama request failed: {exc}") from exc

    def _build_payload(self, messages: list[Message], stream: bool) -> dict:
        return {
            "model": self._model,
            "messages": [{"role": m.role.value, "content": m.content} for m in messages],
            "stream": stream,
        }
