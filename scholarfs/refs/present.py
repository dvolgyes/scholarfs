"""Whether the library knows a paper."""

from scholarfs.state.library import Library
from scholarfs.store.layout import Layout


def present(layout: Layout, state: Library, key: str) -> bool:
    """Return whether ``key`` has a stub, a paper directory or a label."""
    return (
        layout.stub(key).exists()
        or (layout.papers / key).is_dir()
        or any(key in c.papers for c in state.collections.values())
    )
