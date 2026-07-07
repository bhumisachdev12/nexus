import hashlib


def compute_file_hash(content: bytes) -> str:
    """Byte-exact hash of a whole file — how ingestion detects "this exact
    file was already ingested" (requirement 5), independent of how any
    loader parses its contents."""
    return hashlib.sha256(content).hexdigest()


def compute_chunk_hash(text: str) -> str:
    """Hash of one cleaned chunk's text — how incremental re-ingestion
    tells "this specific chunk is unchanged" from "this chunk changed,"
    so unaffected chunks can be reused rather than re-embedded (requirement 6)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
