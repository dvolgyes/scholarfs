"""The ``paperswithcode.co/papers/`` directory."""

from functools import partial

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcfind import pwcfind
from scholarfs.nodes.pwclisted import pwclisted


def pwcpapers(mount: Mount) -> Folder:
    """Return the PwC papers: the cached ones listed, any catalog ID by name."""
    return Folder(partial(pwclisted, mount), find=partial(pwcfind, mount))
