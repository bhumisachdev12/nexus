from typing import ClassVar


class NexusError(Exception):
    """Base class for domain/application errors raised anywhere in core."""


class ConversationNotFoundError(NexusError):
    def __init__(self, conversation_id: object) -> None:
        super().__init__(f"Conversation not found: {conversation_id}")
        self.conversation_id = conversation_id


class LLMProviderError(NexusError):
    """Raised by an LLMProvider adapter when the underlying model call fails."""


class EmbeddingProviderError(NexusError):
    """Raised by an EmbeddingProvider adapter when the underlying call fails."""


class ToolError(NexusError):
    """Base class for every error `ToolExecutor` can produce.

    Each subclass carries a `code` used to populate `ToolErrorInfo.code` —
    a stable, machine-checkable category distinct from the human-readable
    message, so callers can branch on failure kind (e.g. retry a timeout,
    don't retry a validation error) without string-matching messages.
    """

    code: ClassVar[str] = "tool_error"


class ToolNotFoundError(ToolError):
    code: ClassVar[str] = "not_found"

    def __init__(self, name: str) -> None:
        super().__init__(f"Tool not found: {name}")
        self.name = name


class ToolAlreadyRegisteredError(ToolError):
    code: ClassVar[str] = "already_registered"

    def __init__(self, name: str) -> None:
        super().__init__(f"Tool already registered: {name}")
        self.name = name


class ToolDisabledError(ToolError):
    code: ClassVar[str] = "disabled"

    def __init__(self, name: str) -> None:
        super().__init__(f"Tool is disabled: {name}")
        self.name = name


class ToolPermissionDeniedError(ToolError):
    code: ClassVar[str] = "permission_denied"

    def __init__(self, name: str, missing: frozenset[str]) -> None:
        super().__init__(f"Missing permissions for '{name}': {sorted(missing)}")
        self.name = name
        self.missing = missing


class ToolValidationError(ToolError):
    code: ClassVar[str] = "validation_error"


class ToolTimeoutError(ToolError):
    code: ClassVar[str] = "timeout"

    def __init__(self, name: str, timeout_seconds: float) -> None:
        super().__init__(f"Tool '{name}' timed out after {timeout_seconds}s")
        self.name = name


class ToolExecutionFailedError(ToolError):
    code: ClassVar[str] = "execution_failed"


class ToolResultValidationError(ToolError):
    code: ClassVar[str] = "result_validation_error"


class PromptNotFoundError(NexusError):
    def __init__(self, name: str) -> None:
        super().__init__(f"Prompt not found: {name}")
        self.name = name


class JobError(NexusError):
    """Base class for every error `BackgroundJobRunner` can produce.

    Mirrors `ToolError`'s design: specific subclasses mark failures that
    should *never* be retried (validation, permission, cancellation); any
    other exception a handler raises is treated as `JobExecutionError` —
    a transient failure, retried up to the job's `max_retries`.
    """


class JobNotFoundError(JobError):
    def __init__(self, job_id: object) -> None:
        super().__init__(f"Job not found: {job_id}")
        self.job_id = job_id


class JobHandlerNotFoundError(JobError):
    def __init__(self, job_type: str) -> None:
        super().__init__(f"No handler registered for job type: {job_type!r}")
        self.job_type = job_type


class JobValidationError(JobError):
    """The job's payload is invalid — retrying with the same payload can't help."""


class JobPermissionError(JobError):
    """The job isn't allowed to do what it's asking — retrying can't help."""


class JobCancelledError(JobError):
    """Raised internally to mark a job CANCELLED rather than FAILED; never retried."""


class JobExecutionError(JobError):
    """A transient failure during execution — the only `JobError` that gets retried."""


class ProviderNotFoundError(LLMProviderError):
    """Raised by `ProviderRegistry` when looking up a provider name that isn't registered."""

    def __init__(self, name: str) -> None:
        super().__init__(f"Provider not found: {name}")
        self.name = name


class NoAvailableProviderError(LLMProviderError):
    """Raised by `LLMRouter` when no registered provider can serve a request —
    either none are enabled/healthy, or every candidate failed with a
    retryable error and the fallback chain was exhausted. Never retried
    further; there's nothing left to try.
    """


class ProviderTimeoutError(LLMProviderError):
    """Transient — the request exceeded its deadline. Retried via router fallback."""


class ProviderRateLimitError(LLMProviderError):
    """Transient — the provider is throttling requests. Retried via router fallback."""


class ProviderUnavailableError(LLMProviderError):
    """Transient — the provider/service is temporarily unreachable. Retried via router fallback."""


class ProviderAuthenticationError(LLMProviderError):
    """Permanent — missing/invalid credentials. Never retried, and the router
    does not fall back to another provider for this class of failure (mirrors
    `ToolError`/`JobError`: a fixed set of "non-retryable" exception types stop
    execution immediately rather than being silently swallowed by fallback).
    """


class ProviderInvalidRequestError(LLMProviderError):
    """Permanent — the request itself is malformed. Never retried."""


class ProviderModelNotFoundError(LLMProviderError):
    """Permanent — the requested model doesn't exist on this provider. Never retried."""
