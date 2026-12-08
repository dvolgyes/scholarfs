"""One Hub resource as an inventory row."""

import re
from typing import Any

from scholarfs.hf.kinds import KINDS

REPO = re.compile(r"[A-Za-z0-9][\w.-]{0,95}(/[A-Za-z0-9][\w.-]{0,95})?")


def hubitem(kind: str, row: object, source: str) -> dict[str, Any] | None:
    """Return the type, full Hub ID, URL and source of a Hub resource row.

    Args:
        kind: ``models``, ``datasets`` or ``spaces``.
        row: The provider row.
        source: Where the row came from.

    Returns:
        The inventory row; ``None`` when the row has no well-formed Hub ID.
    """
    key = row.get("id") if isinstance(row, dict) else None
    if not isinstance(key, str) or not REPO.fullmatch(key):
        return None
    sort, _, _, prefix = KINDS[kind]
    url = f"https://huggingface.co/{prefix}{key}"
    return {"type": sort, "id": key, "url": url, "sources": [source]}
