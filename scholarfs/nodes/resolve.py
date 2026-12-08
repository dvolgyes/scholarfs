"""The node that a mount path names."""

from pathlib import PurePosixPath

from scholarfs.nodes.descend import descend
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.node import Node
from scholarfs.nodes.paperid import paperid
from scholarfs.nodes.papers import papers
from scholarfs.nodes.top import top


def resolve(mount: Mount, path: str) -> Node:
    """Return the node at ``path``, an absolute path inside the mount.

    ``papers/`` and ``paperid/`` resolve a child by name without listing;
    every other root descends from the root directory.

    Args:
        mount: The mount.
        path: The path.

    Returns:
        The node.

    """
    names = PurePosixPath(path).parts[1:]
    match names:
        case ("papers", *rest):
            return papers(mount, tuple(rest))
        case ("paperid", *rest):
            return paperid(mount, tuple(rest))
        case _:
            return descend(top(mount), names)
