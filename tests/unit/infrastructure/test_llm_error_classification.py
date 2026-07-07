import httpx
import pytest

from nexus.core.exceptions import (
    LLMProviderError,
    ProviderAuthenticationError,
    ProviderInvalidRequestError,
    ProviderModelNotFoundError,
    ProviderRateLimitError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)
from nexus.infrastructure.llm.errors import classify_httpx_error


def _status_error(status: int) -> httpx.HTTPStatusError:
    request = httpx.Request("POST", "https://example.test/chat")
    response = httpx.Response(status, request=request)
    return httpx.HTTPStatusError("boom", request=request, response=response)


@pytest.mark.parametrize(
    "status,expected", [(401, ProviderAuthenticationError), (403, ProviderAuthenticationError)]
)
def test_auth_status_codes_classify_as_authentication_error(status: int, expected: type) -> None:
    assert isinstance(classify_httpx_error("Test", _status_error(status)), expected)


def test_404_classifies_as_model_not_found() -> None:
    assert isinstance(classify_httpx_error("Test", _status_error(404)), ProviderModelNotFoundError)


def test_429_classifies_as_rate_limit() -> None:
    assert isinstance(classify_httpx_error("Test", _status_error(429)), ProviderRateLimitError)


def test_400_classifies_as_invalid_request() -> None:
    assert isinstance(classify_httpx_error("Test", _status_error(400)), ProviderInvalidRequestError)


def test_5xx_classifies_as_unavailable() -> None:
    assert isinstance(classify_httpx_error("Test", _status_error(503)), ProviderUnavailableError)


def test_unmapped_4xx_classifies_as_generic_provider_error() -> None:
    result = classify_httpx_error("Test", _status_error(418))
    assert type(result) is LLMProviderError


def test_timeout_classifies_as_provider_timeout() -> None:
    request = httpx.Request("POST", "https://example.test/chat")
    exc = httpx.ConnectTimeout("timed out", request=request)

    assert isinstance(classify_httpx_error("Test", exc), ProviderTimeoutError)


def test_connection_error_classifies_as_unavailable() -> None:
    request = httpx.Request("POST", "https://example.test/chat")
    exc = httpx.ConnectError("connection refused", request=request)

    assert isinstance(classify_httpx_error("Test", exc), ProviderUnavailableError)


def test_message_includes_the_provider_name() -> None:
    result = classify_httpx_error("Anthropic", _status_error(500))

    assert "Anthropic" in str(result)
