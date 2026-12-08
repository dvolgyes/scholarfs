"""The ``collections/`` node."""

from functools import partial

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.shelf import shelf
from scholarfs.nodes.shelves import shelves


def collections(mount: Mount) -> Folder:
    """Return ``collections/``; ``mkdir`` in it creates a collection."""
    return Folder(partial(shelves, mount), writable=True, find=partial(shelf, mount))
