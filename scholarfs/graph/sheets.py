"""The saved pages of one relationship list."""

from scholarfs.graph.sheet import Sheet
from scholarfs.graph.spot import Spot
from scholarfs.store.layout import Layout


def sheets(layout: Layout, key: str, view: str) -> dict[int, Sheet]:
    """Return the readable saved pages of ``view`` of ``key``, by page number."""
    base = layout.edges(key, view)
    if not base.is_dir():
        return {}
    numbers = sorted(int(p.stem) for p in base.glob("[0-9][0-9][0-9][0-9].json"))
    found = {n: Sheet.load(Spot(key, view, n).path(layout)) for n in numbers}
    return {n: sheet for n, sheet in found.items() if sheet is not None}
