import asyncio
import re
from pathlib import Path

from nexus.core.entities.document import LoadedDocument, TextBlock

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
_LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_INLINE_CODE_RE = re.compile(r"`([^`]*)`")
_EMPHASIS_RE = re.compile(r"(\*\*\*|\*\*|\*|___|__|_)(.*?)\1")


class MarkdownLoader:
    """Loads .md/.markdown, tracking heading lines as section boundaries.

    Consecutive non-blank, non-heading lines are grouped into one
    paragraph block; a heading both starts a new section and becomes its
    own block (so the heading text itself is embedded/searchable too).
    """

    supported_extensions = frozenset({".md", ".markdown"})

    async def load(self, path: Path) -> LoadedDocument:
        raw = await asyncio.to_thread(path.read_text, encoding="utf-8")
        return self._parse(raw, path)

    def _parse(self, raw: str, path: Path) -> LoadedDocument:
        blocks: list[TextBlock] = []
        current_section: str | None = None
        title: str | None = None
        paragraph_lines: list[str] = []

        def flush_paragraph() -> None:
            if paragraph_lines:
                blocks.append(TextBlock(text=" ".join(paragraph_lines), section=current_section))
                paragraph_lines.clear()

        for raw_line in raw.splitlines():
            stripped = raw_line.strip()
            if not stripped:
                flush_paragraph()
                continue

            heading_match = _HEADING_RE.match(stripped)
            cleaned = _strip_inline_markdown(stripped).strip()
            if not cleaned:
                continue

            if heading_match:
                flush_paragraph()
                current_section = cleaned
                title = title or cleaned
                blocks.append(TextBlock(text=cleaned, section=current_section))
                continue

            paragraph_lines.append(cleaned)

        flush_paragraph()
        return LoadedDocument(title=title or path.stem, pages=[blocks], has_pagination=False)


def _strip_inline_markdown(line: str) -> str:
    line = _HEADING_RE.sub(r"\2", line)
    line = _LINK_RE.sub(r"\1", line)
    line = _INLINE_CODE_RE.sub(r"\1", line)
    line = _EMPHASIS_RE.sub(r"\2", line)
    return line
