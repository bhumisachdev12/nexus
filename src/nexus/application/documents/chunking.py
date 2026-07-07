import re
from dataclasses import dataclass
from typing import Protocol

from nexus.core.entities.document import TextBlock

DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 100


@dataclass
class TextSpan:
    """One chunk of text plus its character offset in the flattened source —
    the offset is how `chunk_blocks` later resolves which section a chunk belongs to."""

    text: str
    start: int


class ChunkingStrategy(Protocol):
    def split(self, text: str) -> list[TextSpan]: ...


@dataclass
class FixedSizeChunker:
    """Splits on raw character-count windows, with optional overlap between windows."""

    chunk_size: int = DEFAULT_CHUNK_SIZE
    overlap: int = DEFAULT_CHUNK_OVERLAP

    def split(self, text: str) -> list[TextSpan]:
        if not text:
            return []
        spans = []
        length = len(text)
        step = max(1, self.chunk_size - self.overlap)
        start = 0
        while start < length:
            end = min(start + self.chunk_size, length)
            spans.append(TextSpan(text=text[start:end], start=start))
            if end == length:
                break
            start += step
        return spans


@dataclass
class SentenceChunker:
    """Splits on sentence boundaries, then packs sentences up to `max_chunk_size`."""

    max_chunk_size: int = DEFAULT_CHUNK_SIZE

    def split(self, text: str) -> list[TextSpan]:
        if not text:
            return []
        return _pack(_split_by_regex(_SENTENCE_RE, text), self.max_chunk_size)


@dataclass
class ParagraphChunker:
    """Splits on blank-line-separated paragraphs, then packs up to `max_chunk_size`."""

    max_chunk_size: int = DEFAULT_CHUNK_SIZE

    def split(self, text: str) -> list[TextSpan]:
        if not text:
            return []
        return _pack(_split_by_regex(_PARAGRAPH_RE, text), self.max_chunk_size)


@dataclass
class RecursiveChunker:
    """Tries progressively finer separators (paragraph -> sentence -> word) until
    every piece fits `chunk_size`, then repacks adjacent small pieces together.

    The standard "recursive character splitting" approach: prefer splitting
    on the coarsest boundary that gets a piece under budget, only falling
    back to finer-grained separators for pieces still too large.
    """

    chunk_size: int = DEFAULT_CHUNK_SIZE
    overlap: int = DEFAULT_CHUNK_OVERLAP

    def split(self, text: str) -> list[TextSpan]:
        if not text:
            return []
        pieces = self._split_recursive(text, 0, [_PARAGRAPH_SEP, ". ", " "])
        return _pack(pieces, self.chunk_size)

    def _split_recursive(
        self, text: str, base_offset: int, separators: list[str]
    ) -> list[TextSpan]:
        if len(text) <= self.chunk_size or not separators:
            return [TextSpan(text=text, start=base_offset)] if text.strip() else []

        separator, *rest = separators
        parts = text.split(separator)
        results: list[TextSpan] = []
        offset = base_offset
        for part in parts:
            if part.strip():
                results.extend(self._split_recursive(part, offset, rest))
            offset += len(part) + len(separator)
        return results


_SENTENCE_RE = re.compile(r"[^.!?]*[.!?]+(?:\s+|$)|[^.!?]+$")
_PARAGRAPH_SEP = "\n\n"
_PARAGRAPH_RE = re.compile(r"[^\n]+(?:\n(?!\s*\n)[^\n]+)*")


def _split_by_regex(pattern: re.Pattern[str], text: str) -> list[TextSpan]:
    return [
        TextSpan(text=m.group().strip(), start=m.start())
        for m in pattern.finditer(text)
        if m.group().strip()
    ]


def _pack(spans: list[TextSpan], max_size: int) -> list[TextSpan]:
    """Greedily group adjacent spans together as long as the total stays under `max_size`."""
    packed: list[TextSpan] = []
    current: list[str] = []
    current_start = 0
    current_len = 0

    for span in spans:
        addition = len(span.text) + (1 if current else 0)
        if current and current_len + addition > max_size:
            packed.append(TextSpan(text=" ".join(current), start=current_start))
            current = [span.text]
            current_start = span.start
            current_len = len(span.text)
        else:
            if not current:
                current_start = span.start
            current.append(span.text)
            current_len += addition

    if current:
        packed.append(TextSpan(text=" ".join(current), start=current_start))
    return packed


def build_chunking_strategy(
    name: str, chunk_size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_CHUNK_OVERLAP
) -> ChunkingStrategy:
    if name == "fixed_size":
        return FixedSizeChunker(chunk_size=chunk_size, overlap=overlap)
    if name == "sentence":
        return SentenceChunker(max_chunk_size=chunk_size)
    if name == "paragraph":
        return ParagraphChunker(max_chunk_size=chunk_size)
    if name == "recursive":
        return RecursiveChunker(chunk_size=chunk_size, overlap=overlap)
    raise ValueError(f"Unknown chunking strategy: {name!r}")


def chunk_blocks(
    blocks: list[TextBlock], strategy: ChunkingStrategy
) -> list[tuple[str, str | None]]:
    """Flatten a page's blocks into text, chunk it, and resolve each chunk's section.

    A chunk's section is whichever block's range it starts within — the
    block/section structure is a loader concern, chunking is a uniform
    text-splitting concern; this function is the seam between the two.
    """
    if not blocks:
        return []

    text, ranges = _flatten_blocks(blocks)
    spans = strategy.split(text)
    return [(span.text, _section_at(ranges, span.start)) for span in spans if span.text.strip()]


def _flatten_blocks(blocks: list[TextBlock]) -> tuple[str, list[tuple[int, int, str | None]]]:
    parts = []
    ranges = []
    offset = 0
    for block in blocks:
        start = offset
        parts.append(block.text)
        offset += len(block.text)
        ranges.append((start, offset, block.section))
        parts.append(_PARAGRAPH_SEP)
        offset += len(_PARAGRAPH_SEP)
    return "".join(parts), ranges


def _section_at(ranges: list[tuple[int, int, str | None]], position: int) -> str | None:
    for start, end, section in ranges:
        if start <= position < end:
            return section
    return ranges[-1][2] if ranges else None
