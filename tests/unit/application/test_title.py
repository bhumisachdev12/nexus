from nexus.application.chat.title import generate_title


def test_uses_first_line_when_short() -> None:
    assert generate_title("hello there") == "hello there"


def test_truncates_long_content_with_ellipsis() -> None:
    content = "a" * 80
    title = generate_title(content, max_length=50)

    assert len(title) == 50
    assert title.endswith("…")


def test_uses_only_first_line_of_multiline_content() -> None:
    assert generate_title("first line\nsecond line") == "first line"


def test_strips_surrounding_whitespace() -> None:
    assert generate_title("  hello  \n") == "hello"
