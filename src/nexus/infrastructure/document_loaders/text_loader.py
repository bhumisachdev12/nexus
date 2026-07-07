import asyncio
from pathlib import Path

from nexus.core.entities.document import LoadedDocument, TextBlock


class PlainTextLoader:
    """Loads a .txt file as a single page, single block — no section structure exists."""

    supported_extensions = frozenset({".txt"})

    async def load(self, path: Path) -> LoadedDocument:
        text = await asyncio.to_thread(path.read_text, encoding="utf-8")
        return LoadedDocument(
            title=path.stem,
            pages=[[TextBlock(text=text)]],
            has_pagination=False,
        )
