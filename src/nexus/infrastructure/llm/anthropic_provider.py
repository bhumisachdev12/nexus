import json
from collections.abc import AsyncIterator

import httpx

from nexus.core.entities.conversation import Message, Role
from nexus.core.ports.llm_provider import ProviderHealth
from nexus.infrastructure.llm.errors import classify_httpx_error

DEFAULT_BASE_URL = "https://api.anthropic.com/v1"
ANTHROPIC_VERSION = "2023-06-01"
DEFAULT_MAX_TOKENS = 4096


class AnthropicProvider:
    """LLMProvider implementation backed by Anthropic's Messages API.

    Same Protocol-compatible shape as `OllamaProvider`/`OpenAIProvider`.
    Anthropic's API is the one adapter here that genuinely differs in
    request shape: system messages are a top-level `system` field, not a
    `role: "system"` turn in the `messages` list, and `max_tokens` is
    required — both handled in `_build_payload` so nothing above this
    module needs to know about it. No API key is required to construct
    or register this adapter; a real key is only needed if `chat`/
    `stream_chat` is actually invoked.
    """

    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str = DEFAULT_BASE_URL,
        client: httpx.AsyncClient | None = None,
        timeout: float = 120.0,
        max_tokens: int = DEFAULT_MAX_TOKENS,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self.model_name = model
        self._client = client or httpx.AsyncClient(timeout=timeout)
        self._max_tokens = max_tokens

    async def chat(self, messages: list[Message]) -> str:
        try:
            response = await self._client.post(
                f"{self._base_url}/messages",
                headers=self._headers(),
                json=self._build_payload(messages, stream=False),
            )
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPError as exc:
            raise classify_httpx_error("Anthropic", exc) from exc

        return "".join(block["text"] for block in data["content"] if block["type"] == "text")

    async def stream_chat(self, messages: list[Message]) -> AsyncIterator[str]:
        try:
            async with self._client.stream(
                "POST",
                f"{self._base_url}/messages",
                headers=self._headers(),
                json=self._build_payload(messages, stream=True),
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    chunk = json.loads(line.removeprefix("data: ").strip())
                    if chunk.get("type") != "content_block_delta":
                        continue
                    delta = chunk.get("delta", {}).get("text")
                    if delta:
                        yield delta
        except httpx.HTTPError as exc:
            raise classify_httpx_error("Anthropic", exc) from exc

    async def health(self) -> ProviderHealth:
        # Anthropic has no unauthenticated "list models"/ping endpoint like
        # Ollama's `/api/tags` or OpenAI's `/models` — the cheapest real
        # reachability check is a minimal, valid `/messages` call.
        probe = {
            "model": self.model_name,
            "max_tokens": 1,
            "messages": [{"role": "user", "content": "ping"}],
        }
        try:
            response = await self._client.post(
                f"{self._base_url}/messages", headers=self._headers(), json=probe
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            return ProviderHealth(available=False, detail=str(exc))

        return ProviderHealth(available=True)

    def _headers(self) -> dict[str, str]:
        return {
            "x-api-key": self._api_key,
            "anthropic-version": ANTHROPIC_VERSION,
            "content-type": "application/json",
        }

    def _build_payload(self, messages: list[Message], stream: bool) -> dict:
        system_parts = [m.content for m in messages if m.role == Role.SYSTEM]
        turns = [
            {"role": m.role.value, "content": m.content}
            for m in messages
            if m.role != Role.SYSTEM
        ]
        payload: dict = {
            "model": self.model_name,
            "max_tokens": self._max_tokens,
            "messages": turns,
            "stream": stream,
        }
        if system_parts:
            payload["system"] = "\n".join(system_parts)
        return payload
