"""The entries of ``collections/``."""

from scholarfs.names.collection import SUFFIXES
from scholarfs.nodes.folder import Child
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.shelf import shelf


def shelves(mount: Mount) -> dict[str, Child]:
    """Return the views and sibling files of every collection (D21)."""
    found: dict[str, Child] = {}
    for name in mount.store.state.collections:
        for suffix in ("", *SUFFIXES):
            if child := shelf(mount, name + suffix):
                found[name + suffix] = child
    return found
