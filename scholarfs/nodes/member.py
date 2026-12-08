"""One entry of a collection view, found by its ID."""

from scholarfs.names.key import key
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.paper import paper
from scholarfs.refs.parse import parse
from scholarfs.state.view import View


def member(mount: Mount, shown: View, name: str) -> Folder | None:
    """Return the entry ``name`` of ``shown``, or ``None`` when it is not listed.

    The name is an entry name, or an external ID that the library has
    already resolved; only the ID is read, and no request is sent.

    Args:
        mount: The mount.
        shown: The view.
        name: The entry name.

    Returns:
        The entry directory, or ``None``.
    """
    ref = key(name) or parse(name)
    found = ref and mount.resolver.known(ref)
    state = mount.store.state
    if not found or shown.label is None:
        return None
    if state.label(shown.collection, found) is not shown.label:
        return None
    return paper(mount, found, entry=True)
