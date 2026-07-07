from dataclasses import dataclass, field


@dataclass
class TextBlock:
    """One paragraph/heading-scoped piece of a loaded document.

    `section` is whichever heading was most recently seen before this
    block (by whatever "heading" means for the source format — markdown
    `#`/`##` lines, HTML `<h1>`-`<h6>`, DOCX heading styles); `None` for
    formats with no such structure (plain text, PDF).
    """

    text: str
    section: str | None = None


@dataclass
class LoadedDocument:
    """What a `DocumentLoader` produces — format-specific extraction is done;
    cleaning and chunking happen later, uniformly, regardless of format.
    """

    title: str | None
    pages: list[list[TextBlock]] = field(default_factory=list)
    has_pagination: bool = False
    """True only for formats with real page boundaries (PDF). Everything
    else is loaded as a single logical page."""


@dataclass
class ChunkMetadata:
    source: str
    title: str | None
    page: int | None
    section: str | None
    chunk_index: int
    total_chunks: int
    file_hash: str
    chunk_hash: str
    """Not one of the requirement's named fields, but required to actually
    implement incremental reuse (requirement 6) — it's how a re-ingest
    tells "this chunk is unchanged" from "this chunk's content differs"."""


@dataclass
class DocumentChunk:
    content: str
    metadata: ChunkMetadata
