"""The entries of a collection view."""

from scholarfs.names.entry import entry
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.paper import paper
from scholarfs.nodes.title import title
from scholarfs.state.view import View


def members(mount: Mount, shown: View) -> dict[str, Folder]:
    """Return one entry directory per paper that ``shown`` lists.

    The recommendation view lists nothing until recommendations exist.
    """
    found = mount.store.state.collections.get(shown.collection)
    if found is None or shown.label is None:
        return {}
    return {
        entry(key, title(mount, key)): paper(mount, key, entry=True)
        for key in found.ids(shown.label)
    }
