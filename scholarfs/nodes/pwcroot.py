"""The ``paperswithcode.co/`` root."""

from functools import partial

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcsections import pwcsections


def pwcroot(mount: Mount) -> Folder:
    """Return the Papers with Code catalog root; listing it sends no request."""
    return Folder(partial(pwcsections, mount))
