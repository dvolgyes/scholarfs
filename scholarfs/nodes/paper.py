"""A paper directory node."""

from functools import partial

from scholarfs.nodes.contents import contents
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount


def paper(mount: Mount, key: str, *, entry: bool) -> Folder:
    """Return the directory of ``key``: canonical, or an entry in a list view."""
    return Folder(partial(contents, mount, key, entry=entry), writable=True, paper=key)
