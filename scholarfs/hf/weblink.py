"""A provider URL that may appear in a Markdown autolink."""

import re

SAFE = re.compile(r"https?://[^\s<>\"'`]{1,2000}")


def weblink(value: object) -> str | None:
    """Return ``value`` when it is an http(s) URL without spaces, quotes or angle brackets."""
    return value if isinstance(value, str) and SAFE.fullmatch(value) else None
