"""The ``paperswithcode.co/`` root."""

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcpapers import pwcpapers


def pwcroot(mount: Mount) -> Folder:
    """Return the Papers with Code catalog root."""
    return Folder(lambda: {"papers": pwcpapers(mount)})
