"""The ``status.json`` of a relationship directory."""

from scholarfs.disk.dump import dump
from scholarfs.graph.coverage import coverage
from scholarfs.graph.sheets import sheets
from scholarfs.graph.views import COUNTS
from scholarfs.store.known import known
from scholarfs.store.layout import Layout


def report(layout: Layout, key: str, view: str) -> bytes:
    """Return the coverage of the saved pages of ``view`` of ``key``.

    ``reported_count`` is the count on the paper record. It describes the
    provider's graph, not the saved edges, so the two may differ.

    Args:
        layout: The library paths.
        key: The canonical paper ID.
        view: ``references`` or ``cited-by``.

    Returns:
        The JSON bytes.
    """
    record = known(layout, key) or {}
    found = coverage(sheets(layout, key, view))
    return dump(
        found
        | {
            "paper_id": key,
            "relation": view,
            "reported_count": record.get(COUNTS[view]),
        }
    )
