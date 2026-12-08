"""The stored file or directory that the reader changes through a node."""

from pathlib import Path

from scholarfs.nodes.disk import Disk
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.node import Node
from scholarfs.store.editable import editable
from scholarfs.store.layout import Layout


def backing(layout: Layout, node: Node) -> Path | None:
    """Return the reader file or directory behind ``node``.

    A generated or managed node has none, and gives ``None``.
    """
    match node:
        case Folder(disk=Path() as file) | Disk(path=file) if editable(layout, file):
            return file
    return None
