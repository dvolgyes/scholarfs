"""Display text that is safe in one path component."""

import re
import unicodedata

SPACE = re.compile(r"\s+")
CONTROLS = frozenset({"Cc", "Cf", "Zl", "Zp"})


def clean(text: str) -> str:
    """Return ``text`` as NFC, with ``/`` and control characters as single spaces.

    Args:
        text: Provider text, such as a title.

    Returns:
        The text with runs of whitespace collapsed and the ends stripped.
    """
    text = unicodedata.normalize("NFC", text)
    text = "".join(
        " " if c == "/" or unicodedata.category(c) in CONTROLS else c for c in text
    )
    return SPACE.sub(" ", text).strip()
