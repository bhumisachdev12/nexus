import json
from collections.abc import AsyncIterator

import httpx

from nexus.core.entities.conversation import Message
from nexus.core.ports.llm_provider import ProviderHealth
from nexus.infrastructure.llm.errors import classify_httpx_error

DEFAULT_BASE_URL = "https://api.openai.com/v1"


class OpenAIProvider:
    """LLMProvider implementation backed by OpenAI's chat completions API.

    Same shape as `OllamaProvider` (Protocol-compatible, transport errors
    translated via `classify_httpx_error`) — the only provider-specific
    parts are the request/response bodies and the bearer-token header.
    No API key is required to construct or register this adapter; a real
    key is only needed if `chat`/`stream_chat` is actually invoked.
    """

    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str = DEFAULT_BASE_URL,
        client: httpx.AsyncClient | None = None,
        timeout: float = 120.0,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self.model_name = model
        self._client = client or httpx.AsyncClient(timeout=timeout)

    async def chat(self, messages: list[Message]) -> str:
        try:
            response = await self._client.post(
                f"{self._base_url}/chat/completions",
                headers=self._headers(),
                json=self._build_payload(messages, stream=False),
            )
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPError as exc:
            raise classify_httpx_error("OpenAI", exc) from exc

        return data["choices"][0]["message"]["content"]

    async def stream_chat(self, messages: list[Message]) -> AsyncIterator[str]:
        try:
            async with self._client.stream(
                "POST",
                f"{self._base_url}/chat/completions",
                headers=self._headers(),
                json=self._build_payload(messages, stream=True),
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    payload = line.removeprefix("data: ").strip()
                    if payload == "[DONE]":
                        break
                    chunk = json.loads(payload)
                    delta = chunk["choices"][0].get("delta", {}).get("content")
                    if delta:
                        yield delta
        except httpx.HTTPError as exc:
            raise classify_httpx_error("OpenAI", exc) from exc

    async def health(self) -> ProviderHealth:
        try:
            response = await self._client.get(f"{self._base_url}/models", headers=self._headers())
            response.raise_for_status()
        except httpx.HTTPError as exc:
            return ProviderHealth(available=False, detail=str(exc))

        return ProviderHealth(available=True)

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._api_key}"}

    def _build_payload(self, messages: list[Message], stream: bool) -> dict:
        return {
            "model": self.model_name,
            "messages": [{"role": m.role.value, "content": m.content} for m in messages],
            "stream": stream,
        }
