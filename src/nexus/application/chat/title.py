MAX_TITLE_LENGTH = 50


def generate_title(content: str, max_length: int = MAX_TITLE_LENGTH) -> str:
    """Derive a conversation title from the user's first message.

    Deliberately simple (first line, truncated) — a placeholder for an
    LLM-generated summary later. Callers only need to know it takes the
    first message and returns a title, so swapping the implementation
    won't touch anything upstream.
    """
    first_line = content.strip().splitlines()[0].strip() if content.strip() else ""
    if len(first_line) <= max_length:
        return first_line
    return first_line[: max_length - 1].rstrip() + "…"
