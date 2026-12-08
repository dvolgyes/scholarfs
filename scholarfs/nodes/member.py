"""One entry of a collection view, found by its ID."""

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.paper import paper
from scholarfs.nodes.suggested import suggested
from scholarfs.refs.reference import reference
from scholarfs.state.view import Kind, View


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
    ref = reference(name)
    found = ref and mount.resolver.known(ref)
    if not found:
        return None
    if shown.kind is Kind.RECOMMENDATION:
        listed = found in suggested(mount, shown.collection)[1]
    else:
        listed = mount.store.state.label(shown.collection, found) is shown.label
    return paper(mount, found, entry=True) if listed else None
