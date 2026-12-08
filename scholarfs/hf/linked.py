"""The resources that a Hub paper record embeds."""

from typing import Any

from scholarfs.hf.hubitem import hubitem
from scholarfs.hf.kinds import KINDS


def linked(record: dict[str, Any], kind: str) -> list[dict[str, Any]]:
    """Return the well-formed ``kind`` resources embedded in ``record``.

    Args:
        record: The Hub paper record.
        kind: ``models``, ``datasets`` or ``spaces``.

    Returns:
        The inventory rows, with the source ``paper_record``.
    """
    rows = record.get(KINDS[kind][1])
    found = (
        hubitem(kind, r, "paper_record")
        for r in (rows if isinstance(rows, list) else [])
    )
    return [r for r in found if r is not None]
