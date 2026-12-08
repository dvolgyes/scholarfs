"""Entry names: ``<id> - <abbreviated title>``."""

import re

from scholarfs.names.clean import clean
from scholarfs.names.cut import cut

S2_ID = re.compile(r"[0-9a-f]{40}")
TITLE_CHARS = 60
NAME_BYTES = 255


def entry(key: str, title: str | None) -> str:
    """Return the entry name of a paper or an author.

    Args:
        key: The ID that lookup reads back.
        title: The display title; ``None`` or blank gives ``Untitled``.

    Returns:
        ``<key> - <title>``, with the title cleaned and cut to 60
        characters, and shortened further to fit in 255 bytes.
    """
    shown = cut(clean(title or ""), TITLE_CHARS) or "Untitled"
    prefix = f"{key} - "
    while len((prefix + shown).encode()) > NAME_BYTES:
        shown = cut(shown, len(shown) - 1)
    return prefix + shown
