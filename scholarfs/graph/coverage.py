"""How much of a relationship list the saved pages hold."""

from collections.abc import Mapping

from scholarfs.graph.sheet import Sheet

UNFETCHED = "unfetched"
PARTIAL = "partial"
COMPLETE = "complete"


def coverage(saved: Mapping[int, Sheet]) -> dict[str, object]:
    """Return the state, the saved pages, the last fetch time and any total.

    The list is complete when pages 1 to n are saved and page n is the
    last. Any gap, or a missing last page, leaves it partial; no page
    leaves it unfetched. A failure never makes a list complete.

    Args:
        saved: The saved pages by number.

    Returns:
        ``state``, ``pages``, ``fetched_at``, ``total`` and ``edges``.
    """
    pages = sorted(saved)
    state = UNFETCHED
    if pages:
        whole = pages == list(range(1, len(pages) + 1))
        state = COMPLETE if whole and saved[pages[-1]].next is None else PARTIAL
    totals = [s.total for s in saved.values() if s.total is not None]
    return {
        "state": state,
        "pages": pages,
        "fetched_at": max((s.fetched_at for s in saved.values()), default=None),
        "total": totals[-1] if totals else None,
        "edges": sum(len(s.items) for s in saved.values()),
    }
