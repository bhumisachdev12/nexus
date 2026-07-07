import re
import unicodedata

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_REPEATED_SPACES = re.compile(r"[ \t]+")
_EXCESSIVE_BLANK_LINES = re.compile(r"\n{3,}")


def clean_text(text: str) -> str:
    """Format-agnostic text hygiene, applied uniformly after any loader.

    Deliberately separate from loading: loaders do format-specific
    extraction (PDF/DOCX/HTML parsing), this does the same normalization
    regardless of where the text came from — unicode normalization,
    stripped control characters, collapsed whitespace.
    """
    text = unicodedata.normalize("NFKC", text)
    text = _CONTROL_CHARS.sub("", text)
    text = _REPEATED_SPACES.sub(" ", text)
    text = _EXCESSIVE_BLANK_LINES.sub("\n\n", text)
    return text.strip()
