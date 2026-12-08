"""Whether a relationship list has a saved page, without reading one."""

from scholarfs.disk.isdir import isdir
from scholarfs.store.layout import Layout


def paged(layout: Layout, key: str, view: str) -> bool:
    """Return whether ``view`` of ``key`` has a saved page file."""
    base = layout.edges(key, view)
    return isdir(base) and any(base.glob("[0-9][0-9][0-9][0-9].json"))
