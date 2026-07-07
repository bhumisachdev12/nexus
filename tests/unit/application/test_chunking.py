import pytest

from nexus.application.documents.chunking import (
    FixedSizeChunker,
    ParagraphChunker,
    RecursiveChunker,
    SentenceChunker,
    build_chunking_strategy,
    chunk_blocks,
)
from nexus.core.entities.document import TextBlock


def test_fixed_size_chunker_splits_into_exact_windows() -> None:
    spans = FixedSizeChunker(chunk_size=10, overlap=0).split("a" * 25)

    assert [len(s.text) for s in spans] == [10, 10, 5]
    assert [s.start for s in spans] == [0, 10, 20]


def test_fixed_size_chunker_overlaps_windows() -> None:
    spans = FixedSizeChunker(chunk_size=10, overlap=3).split("abcdefghijklmnopqrst")

    assert spans[0].text == "abcdefghij"
    assert spans[1].start == 7
    assert spans[1].text.startswith("hij")


def test_fixed_size_chunker_empty_text_returns_nothing() -> None:
    assert FixedSizeChunker().split("") == []


def test_sentence_chunker_splits_on_sentence_boundaries() -> None:
    text = "One sentence here. Two sentences here! Three, is this one?"
    spans = SentenceChunker(max_chunk_size=25).split(text)

    assert all(len(s.text) <= 35 for s in spans)  # packed sentences may slightly exceed max
    assert "One sentence here." in spans[0].text


def test_sentence_chunker_packs_short_sentences_together() -> None:
    text = "Hi. Ok. Sure. Yes."
    spans = SentenceChunker(max_chunk_size=1000).split(text)

    assert len(spans) == 1
    assert spans[0].text == "Hi. Ok. Sure. Yes."


def test_paragraph_chunker_splits_on_blank_lines() -> None:
    text = "Paragraph one line.\n\nParagraph two line."
    spans = ParagraphChunker(max_chunk_size=15).split(text)

    assert len(spans) == 2
    assert spans[0].text == "Paragraph one line."
    assert spans[1].text == "Paragraph two line."


def test_paragraph_chunker_joins_multi_line_paragraphs() -> None:
    text = "Line one\nLine two\n\nNext paragraph"
    spans = ParagraphChunker(max_chunk_size=1000).split(text)

    assert len(spans) == 1
    assert "Line one\nLine two" in spans[0].text


def test_recursive_chunker_keeps_small_text_whole() -> None:
    text = "Just a short sentence."
    spans = RecursiveChunker(chunk_size=1000).split(text)

    assert len(spans) == 1
    assert spans[0].text == text


def test_recursive_chunker_splits_large_text_under_budget() -> None:
    text = ("Sentence number " + "x" * 40 + ". ") * 20
    spans = RecursiveChunker(chunk_size=100, overlap=0).split(text)

    assert len(spans) > 1
    assert all(len(s.text) <= 100 for s in spans)


def test_build_chunking_strategy_dispatches_by_name() -> None:
    assert isinstance(build_chunking_strategy("fixed_size"), FixedSizeChunker)
    assert isinstance(build_chunking_strategy("sentence"), SentenceChunker)
    assert isinstance(build_chunking_strategy("paragraph"), ParagraphChunker)
    assert isinstance(build_chunking_strategy("recursive"), RecursiveChunker)


def test_build_chunking_strategy_rejects_unknown_name() -> None:
    with pytest.raises(ValueError, match="Unknown chunking strategy"):
        build_chunking_strategy("not-a-real-strategy")


def test_chunk_blocks_resolves_section_per_chunk() -> None:
    blocks = [
        TextBlock(text="Intro", section="Intro"),
        TextBlock(text="Intro body content here.", section="Intro"),
        TextBlock(text="Details", section="Details"),
        TextBlock(text="Details body content here.", section="Details"),
    ]

    chunks = chunk_blocks(blocks, ParagraphChunker(max_chunk_size=30))

    sections = {section for _text, section in chunks}
    assert sections == {"Intro", "Details"}


def test_chunk_blocks_empty_input_returns_nothing() -> None:
    assert chunk_blocks([], ParagraphChunker()) == []
