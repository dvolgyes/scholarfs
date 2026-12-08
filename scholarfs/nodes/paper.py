"""A paper directory node."""

from functools import partial

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.held import held
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.sibling import sibling


def paper(mount: Mount, key: str, *, entry: bool) -> Folder:
    """Return the directory of ``key``: canonical, or an entry in a list view."""
    return Folder(
        partial(held, mount, key, entry=entry),
        writable=True,
        find=partial(sibling, mount, key, entry=entry),
        paper=key,
    )
