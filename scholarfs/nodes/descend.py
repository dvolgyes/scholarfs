"""The node below a directory node."""

from collections.abc import Iterable
from errno import ENOENT, ENOTDIR

from scholarfs.errors import FsError
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.node import Node


def descend(node: Node, names: Iterable[str]) -> Node:
    """Return the node that ``names`` reach from ``node``, one entry at a time.

    Args:
        node: The start.
        names: The path components below it.

    Returns:
        The node.

    Raises:
        FsError: ``ENOENT`` for a missing entry; ``ENOTDIR`` below a file
            or a link.
    """
    for name in names:
        if not isinstance(node, Folder):
            raise FsError(ENOTDIR, "")
        child = node.find(name) if node.find else node.children().get(name)
        if child is None:
            raise FsError(ENOENT, "")
        node = child
    return node
