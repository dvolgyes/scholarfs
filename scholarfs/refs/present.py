"""Whether the library knows a paper."""

from scholarfs.disk.exists import exists
from scholarfs.disk.isdir import isdir
from scholarfs.state.library import Library
from scholarfs.store.layout import Layout


def present(layout: Layout, state: Library, key: str) -> bool:
    """Return whether ``key`` has a stub, a paper directory or a label."""
    return (
        exists(layout.stub(key))
        or isdir(layout.papers / key)
        or any(key in c.papers for c in state.collections.values())
    )
