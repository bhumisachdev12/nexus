import asyncio
from pathlib import Path

from bs4 import BeautifulSoup

from nexus.core.entities.document import LoadedDocument, TextBlock

_BLOCK_TAGS = ["p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "div", "td", "blockquote"]
_HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}


class HtmlLoader:
    """Loads .html/.htm, tracking <h1>-<h6> tags (in document order) as section boundaries."""

    supported_extensions = frozenset({".html", ".htm"})

    async def load(self, path: Path) -> LoadedDocument:
        raw = await asyncio.to_thread(path.read_text, encoding="utf-8")
        return await asyncio.to_thread(self._parse, raw, path)

    def _parse(self, raw: str, path: Path) -> LoadedDocument:
        soup = BeautifulSoup(raw, "html.parser")
        for tag in soup(["script", "style"]):
            tag.decompose()

        title_tag = soup.find("title")
        title = title_tag.get_text(strip=True) if title_tag else path.stem

        root = soup.body or soup
        blocks: list[TextBlock] = []
        current_section: str | None = None

        for tag in root.find_all(_BLOCK_TAGS):
            if tag.find_parent(_BLOCK_TAGS) is not None:
                continue  # avoid double-counting a block tag nested inside another one
            text = tag.get_text(" ", strip=True)
            if not text:
                continue
            if tag.name in _HEADING_TAGS:
                current_section = text
            blocks.append(TextBlock(text=text, section=current_section))

        return LoadedDocument(title=title, pages=[blocks], has_pagination=False)
