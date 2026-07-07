from dataclasses import dataclass, field
from datetime import datetime
from enum import IntEnum, StrEnum


class ProviderType(StrEnum):
    OLLAMA = "ollama"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"
    GROQ = "groq"
    OPENROUTER = "openrouter"


class CostTier(IntEnum):
    """Ordered so `LowestCostStrategy` can sort on the enum value directly."""

    FREE = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3


class LatencyTier(IntEnum):
    """Ordered so `LowestLatencyStrategy` can sort on the enum value directly."""

    LOW = 0
    MEDIUM = 1
    HIGH = 2


@dataclass
class ProviderInfo:
    """Static/semi-static metadata about a registered provider — what routing
    strategies read to decide which provider(s) to try, and in what order.

    Deliberately holds no behavior and no reference to the concrete adapter —
    `ProviderRegistry` pairs this with an `LLMProvider` instance, but strategies
    only ever see `ProviderInfo` (via `ProviderStatus`), never the adapter itself.
    """

    name: str
    provider_type: ProviderType
    supported_models: list[str] = field(default_factory=list)
    supports_streaming: bool = True
    supports_tool_calling: bool = False
    supports_reasoning: bool = False
    supports_embeddings: bool = False
    max_context_tokens: int = 4096
    priority: int = 100
    """Lower runs earlier under priority-based strategies."""
    cost_tier: CostTier = CostTier.MEDIUM
    latency_tier: LatencyTier = LatencyTier.MEDIUM
    is_local: bool = True
    enabled: bool = True


@dataclass
class ProviderMetrics:
    """Rolling health/performance counters for one provider — owned and
    mutated only by `ProviderHealthMonitor`.
    """

    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    total_latency_seconds: float = 0.0
    last_success: datetime | None = None
    last_failure: datetime | None = None
    consecutive_failures: int = 0

    @property
    def average_latency_seconds(self) -> float:
        if self.successful_requests == 0:
            return 0.0
        return self.total_latency_seconds / self.successful_requests


@dataclass
class ProviderStatus:
    """What routing strategies and `ProviderRegistry` callers actually consult:
    static metadata + live metrics + a computed healthy flag, bundled together
    so a strategy never has to reach into two separate lookups per provider.
    """

    info: ProviderInfo
    metrics: ProviderMetrics
    healthy: bool = True
