"""The ``papers/`` tree: canonical paper directories, reached by name."""

from errno import ENOENT

from scholarfs.errors import FsError
from scholarfs.names.entry import S2_ID
from scholarfs.nodes.descend import descend
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.link import Link
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.node import Node
from scholarfs.nodes.paper import paper
from scholarfs.refs.present import present


def papers(mount: Mount, names: tuple[str, ...]) -> Node:
    """Return the node at ``papers/<names>``; never sends a request.

    ``papers/`` lists nothing, and is writable so that ``mv`` of a paper
    directory reaches the mount. A retired ID is a link to its canonical
    directory; an ID that the library does not know is absent.

    Args:
        mount: The mount.
        names: The path components below ``papers/``.

    Returns:
        The node.

    Raises:
        FsError: ``ENOENT`` for an unknown or malformed ID.
    """
    if not names:
        return Folder(writable=True)
    key = names[0]
    if not S2_ID.fullmatch(key):
        raise FsError(ENOENT, "")
    state = mount.store.state
    found = state.canonical(key)
    if found != key:
        return descend(Link(f"{mount.point}/papers/{found}"), names[1:])
    if not present(mount.layout, state, key):
        raise FsError(ENOENT, "")
    return descend(paper(mount, key, entry=False), names[1:])
