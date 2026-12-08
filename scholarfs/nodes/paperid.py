"""The ``paperid/`` tree: links by any reference."""

from errno import ENOENT

from scholarfs.errors import FsError
from scholarfs.nodes.descend import descend
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.link import Link
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.node import Node
from scholarfs.refs.parse import parse


def paperid(mount: Mount, names: tuple[str, ...]) -> Node:
    """Return the node at ``paperid/<names>``.

    A reference that the library does not know costs one request; a name
    outside the reference forms is absent without one.

    Args:
        mount: The mount.
        names: The path components below ``paperid/``.

    Returns:
        The node: ``paperid/`` itself, which lists nothing, or a link.

    Raises:
        FsError: ``ENOENT`` for a malformed reference or one that S2 does
            not know; the errno of a failed request.
    """
    if not names:
        return Folder()
    ref = parse(names[0])
    if ref is None:
        raise FsError(ENOENT, "")
    found = mount.resolver.find(ref)
    if found is None:
        raise FsError(ENOENT, f"paperid/{names[0]}: unknown to S2")
    return descend(Link(f"{mount.point}/papers/{found}"), names[1:])
