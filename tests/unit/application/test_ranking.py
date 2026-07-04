from datetime import UTC, datetime, timedelta
from uuid import uuid4

from nexus.application.memory.ranking import RankingWeights, rank_memories
from nexus.core.entities.memory import MemoryRecord, MemoryType

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _record(*, created_at: datetime = NOW, importance_score: float = 0.5) -> MemoryRecord:
    return MemoryRecord(
        id=uuid4(),
        memory_type=MemoryType.EPISODIC,
        content="content",
        source="test",
        created_at=created_at,
        importance_score=importance_score,
    )


def test_lower_distance_ranks_higher_when_recency_and_importance_tied() -> None:
    close = _record()
    far = _record()

    ranked = rank_memories([(far, 0.8), (close, 0.1)], now=NOW, top_k=2)

    assert [r.record.id for r in ranked] == [close.id, far.id]
    assert ranked[0].similarity > ranked[1].similarity


def test_more_recent_memory_ranks_higher_when_similarity_and_importance_tied() -> None:
    recent = _record(created_at=NOW)
    old = _record(created_at=NOW - timedelta(days=30))

    ranked = rank_memories([(old, 0.3), (recent, 0.3)], now=NOW, top_k=2)

    assert ranked[0].record.id == recent.id
    assert ranked[0].recency_score > ranked[1].recency_score


def test_higher_importance_ranks_higher_when_similarity_and_recency_tied() -> None:
    important = _record(importance_score=0.9)
    unimportant = _record(importance_score=0.1)

    ranked = rank_memories([(unimportant, 0.3), (important, 0.3)], now=NOW, top_k=2)

    assert ranked[0].record.id == important.id


def test_top_k_truncates_results() -> None:
    candidates = [(_record(), 0.1 * i) for i in range(10)]

    ranked = rank_memories(candidates, now=NOW, top_k=3)

    assert len(ranked) == 3


def test_zero_weight_removes_that_signals_influence() -> None:
    high_importance_far = _record(importance_score=1.0)
    low_importance_close = _record(importance_score=0.0)

    weights = RankingWeights(similarity=1.0, recency=0.0, importance=0.0)
    ranked = rank_memories(
        [(high_importance_far, 0.9), (low_importance_close, 0.1)],
        now=NOW,
        top_k=2,
        weights=weights,
    )

    assert ranked[0].record.id == low_importance_close.id


def test_recency_score_decays_to_half_at_one_half_life() -> None:
    half_life_hours = 24.0
    record = _record(created_at=NOW - timedelta(hours=half_life_hours))

    ranked = rank_memories(
        [(record, 0.0)], now=NOW, top_k=1, half_life_hours=half_life_hours
    )

    assert abs(ranked[0].recency_score - 0.5) < 1e-9
