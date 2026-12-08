"""The embedded and listed resources of a Hub paper, without duplicates."""

from typing import Any

from scholarfs.hf.linked import linked


def merged(
    record: dict[str, Any], kind: str, listing: dict[str, Any] | None
) -> dict[str, dict[str, Any]]:
    """Return the ``kind`` resources by ID; a resource from both sources names both.

    Args:
        record: The Hub paper record.
        kind: ``models``, ``datasets`` or ``spaces``.
        listing: The ``filter=arxiv:<id>`` inventory; ``None`` when unavailable.

    Returns:
        The rows, embedded ones first.
    """
    rows = {r["id"]: r for r in linked(record, kind)}
    for row in (listing or {}).get("items", []):
        if row["id"] in rows:
            rows[row["id"]]["sources"] += row["sources"]
        else:
            rows[row["id"]] = row
    return rows
