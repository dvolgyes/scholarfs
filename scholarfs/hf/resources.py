"""The ``hf-<arxiv id>-<kind>.json`` content of a Hub paper."""

from typing import Any

from scholarfs.hf.gaps import gaps
from scholarfs.hf.kinds import KINDS
from scholarfs.hf.linked import linked
from scholarfs.hf.merged import merged


def resources(
    record: dict[str, Any],
    kind: str,
    listing: dict[str, Any] | None,
    problems: list[dict[str, Any]],
) -> dict[str, Any]:
    """Return the embedded and listed ``kind`` resources, with their coverage.

    The list is complete only when the Hub listing finished its pages and
    holds at least the reported total.

    Args:
        record: The Hub paper record.
        kind: ``models``, ``datasets`` or ``spaces``.
        listing: The ``filter=arxiv:<id>`` inventory; ``None`` when unavailable.
        problems: Why the listing is missing or stale; they do not change the coverage.

    Returns:
        The inventory with its counts, coverage and reasons.
    """
    rows = merged(record, kind, listing)
    total = record.get(KINDS[kind][2])
    missing = gaps(listing, len(rows), total)
    return {
        "arxiv": record.get("id"),
        "type": KINDS[kind][0],
        "reported_total": total,
        "embedded": len(linked(record, kind)),
        "listed": None if listing is None else len(listing["items"]),
        "count": len(rows),
        "coverage": "partial" if missing else "complete",
        "reasons": [*problems, *missing],
        "items": list(rows.values()),
    }
