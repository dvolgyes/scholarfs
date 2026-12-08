"""Log text without URL credentials or query values."""

import re

from scholarfs.fs.bare import bare

URL = re.compile(r"\bhttps?://[^\s\"'<>]+")


def scrub(text: str) -> str:
    """Return ``text`` with every URL reduced by ``bare``."""
    return URL.sub(lambda m: bare(m.group()), text)
