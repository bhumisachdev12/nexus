from dataclasses import dataclass
from datetime import datetime

from nexus.core.entities.memory import MemoryRecord

DEFAULT_RECENCY_HALF_LIFE_HOURS = 72.0


@dataclass
class RankingWeights:
    """How much each signal contributes to a memory's final rank.

    Expected (not enforced) to sum to ~1.0 so `combined_score` stays in a
    roughly comparable range across queries.
    """

    similarity: float = 0.5
    recency: float = 0.3
    importance: float = 0.2


@dataclass
class RankedMemory:
    record: MemoryRecord
    similarity: float
    recency_score: float
    combined_score: float


def rank_memories(
    candidates: list[tuple[MemoryRecord, float]],
    *,
    now: datetime,
    top_k: int,
    weights: RankingWeights | None = None,
    half_life_hours: float = DEFAULT_RECENCY_HALF_LIFE_HOURS,
) -> list[RankedMemory]:
    """Re-rank vector-similarity candidates by similarity + recency + importance.

    `candidates` is `(record, distance)` pairs straight from a VectorStore
    query — retrieval isn't "pick the top_k by distance," it's "pick the
    top_k by this combined score," which is why the vector store is asked
    for more candidates than `top_k` upstream (see MemoryManager).
    """
    weights = weights or RankingWeights()
    ranked = [
        _rank_one(record, distance, now=now, weights=weights, half_life_hours=half_life_hours)
        for record, distance in candidates
    ]
    ranked.sort(key=lambda m: m.combined_score, reverse=True)
    return ranked[:top_k]


def _rank_one(
    record: MemoryRecord,
    distance: float,
    *,
    now: datetime,
    weights: RankingWeights,
    half_life_hours: float,
) -> RankedMemory:
    similarity = _similarity_from_distance(distance)
    recency = _recency_score(record.created_at, now=now, half_life_hours=half_life_hours)
    combined = (
        weights.similarity * similarity
        + weights.recency * recency
        + weights.importance * record.importance_score
    )
    return RankedMemory(
        record=record, similarity=similarity, recency_score=recency, combined_score=combined
    )


def _similarity_from_distance(distance: float) -> float:
    """Approximate a [0, 1] similarity from a vector store distance.

    Exact for cosine distance on normalized embeddings (similarity = 1 -
    distance); clamped so backends with a different distance metric can't
    push the combined score outside a sane range.
    """
    return max(0.0, min(1.0, 1.0 - distance))


def _recency_score(created_at: datetime, *, now: datetime, half_life_hours: float) -> float:
    """Exponential decay: 1.0 at creation, 0.5 after one half-life, etc."""
    hours_elapsed = max(0.0, (now - created_at).total_seconds() / 3600)
    return 0.5 ** (hours_elapsed / half_life_hours)
