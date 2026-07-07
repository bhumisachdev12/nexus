from dataclasses import dataclass


@dataclass
class IngestionResult:
    source: str
    is_duplicate: bool
    total_chunks: int
    chunks_stored: int
    chunks_reused: int
    chunks_removed: int


@dataclass
class DocumentSummary:
    """One ingested document, as `DocumentIngestionService.list_documents()`
    reconstructs it from its stored chunks — there's no separate "documents"
    table; a document *is* the set of chunks sharing one `source` path.
    """

    source: str
    title: str | None
    indexed_chunks: int
    file_hash: str
