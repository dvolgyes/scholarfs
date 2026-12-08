"""A PwC paper directory node."""

from functools import partial

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcentries import pwcentries


def pwcpaper(mount: Mount, key: str) -> Folder:
    """Return the directory of the PwC paper ``key``."""
    return Folder(partial(pwcentries, mount, key))
