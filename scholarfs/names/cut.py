"""Shortening of display text."""

import unicodedata


def cut(text: str, chars: int) -> str:
    """Return at most ``chars`` characters of ``text``.

    A combining sequence is kept whole or dropped whole.

    Args:
        text: The text.
        chars: The most characters to keep.

    Returns:
        The prefix, without trailing spaces.
    """
    if len(text) <= chars:
        return text
    end = chars
    while end > 0 and unicodedata.combining(text[end]):
        end -= 1
    return text[:end].rstrip()
