"""A search root node."""

from functools import partial

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.query import query


def queries(mount: Mount, root: str) -> Folder:
    """Return a search root: it lists the searches that ran in this session."""
    names = mount.memory.searches.names
    return Folder(
        lambda: {name: query(mount, root, name) for name in names(root)},
        find=partial(query, mount, root),
    )
