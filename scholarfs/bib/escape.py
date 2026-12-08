"""Provider text as the inside of a braced BibTeX value."""

import re

SPECIAL = re.compile(r"(?<!\\)([&%#])")


def escape(text: str) -> str:
    """Return ``text`` on one line, with balanced braces and ``& % #`` escaped.

    Unbalanced braces would end the value early or swallow the rest of the
    file, so all braces go when they do not balance.
    """
    text = " ".join(text.split())
    depth = 0
    for char in text:
        depth += {"{": 1, "}": -1}.get(char, 0)
        if depth < 0:
            break
    if depth:
        text = text.replace("{", "").replace("}", "")
    return SPECIAL.sub(r"\\\1", text)
