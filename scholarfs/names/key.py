"""The ID of an entry name; the title part is never read."""

import re

from scholarfs.names.entry import S2_ID


def key(name: str, *, pattern: re.Pattern[str] = S2_ID) -> str | None:
    """Return the ID that the entry name ``name`` starts with.

    Args:
        name: Exactly the ID, or the ID followed by `` - `` and any text.
        pattern: The form of the ID.

    Returns:
        The ID, or ``None`` when ``name`` is not an entry name.
    """
    head = name.split(" - ", 1)[0]
    if pattern.fullmatch(head) and (head == name or name.startswith(head + " - ")):
        return head
    return None
