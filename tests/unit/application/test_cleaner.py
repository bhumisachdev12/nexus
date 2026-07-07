import unicodedata

from nexus.application.documents.cleaner import clean_text


def test_collapses_repeated_spaces_and_tabs() -> None:
    assert clean_text("hello    world\t\tagain") == "hello world again"


def test_collapses_excessive_blank_lines() -> None:
    assert clean_text("para one\n\n\n\n\npara two") == "para one\n\npara two"


def test_strips_control_characters() -> None:
    assert clean_text("hello\x00\x08world") == "helloworld"


def test_strips_leading_and_trailing_whitespace() -> None:
    assert clean_text("   hello world   ") == "hello world"


def test_normalizes_unicode() -> None:
    precomposed = unicodedata.normalize("NFC", "café")
    decomposed = unicodedata.normalize("NFD", precomposed)

    assert clean_text(decomposed) == precomposed


def test_preserves_ordinary_paragraph_structure() -> None:
    text = "First paragraph.\n\nSecond paragraph."
    assert clean_text(text) == text
