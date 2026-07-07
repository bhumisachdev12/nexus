import httpx

from nexus.core.exceptions import (
    LLMProviderError,
    ProviderAuthenticationError,
    ProviderInvalidRequestError,
    ProviderModelNotFoundError,
    ProviderRateLimitError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)

_AUTH_STATUS_CODES = frozenset({401, 403})


def classify_httpx_error(provider_name: str, exc: httpx.HTTPError) -> LLMProviderError:
    """Translate a raw `httpx` failure into the specific `LLMProviderError`
    subclass `LLMRouter` needs to decide retryable vs non-retryable —
    shared by every httpx-based provider adapter so this classification
    logic exists exactly once.
    """
    message = f"{provider_name} request failed: {exc}"

    if isinstance(exc, httpx.TimeoutException):
        return ProviderTimeoutError(message)

    if isinstance(exc, httpx.HTTPStatusError):
        status = exc.response.status_code
        if status in _AUTH_STATUS_CODES:
            return ProviderAuthenticationError(message)
        if status == 404:
            return ProviderModelNotFoundError(message)
        if status == 429:
            return ProviderRateLimitError(message)
        if status == 400:
            return ProviderInvalidRequestError(message)
        if status >= 500:
            return ProviderUnavailableError(message)
        return LLMProviderError(message)

    return ProviderUnavailableError(message)
