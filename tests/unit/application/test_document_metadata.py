from nexus.application.documents.metadata import compute_chunk_hash, compute_file_hash


def test_file_hash_is_deterministic() -> None:
    content = b"some file bytes"
    assert compute_file_hash(content) == compute_file_hash(content)


def test_file_hash_differs_for_different_content() -> None:
    assert compute_file_hash(b"content a") != compute_file_hash(b"content b")


def test_chunk_hash_is_deterministic() -> None:
    text = "identical chunk text"
    assert compute_chunk_hash(text) == compute_chunk_hash(text)


def test_chunk_hash_differs_for_different_text() -> None:
    assert compute_chunk_hash("chunk a") != compute_chunk_hash("chunk b")
