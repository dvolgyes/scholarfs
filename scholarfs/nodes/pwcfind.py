"""The lookup of a PwC paper by catalog ID."""

from scholarfs.nodes.folder import Child
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcpaper import pwcpaper
from scholarfs.nodes.pwcrecord import pwcrecord
from scholarfs.pwc.patterns import PWC_ID


def pwcfind(mount: Mount, name: str) -> Child | None:
    """Return the directory of the PwC paper ``name``; one request when not cached.

    A paper that the catalog lacks fails with ``ENOENT``; a failed request
    fails with its errno.

    Args:
        mount: The mount.
        name: The entry name.

    Returns:
        The directory; ``None`` for a name that is not a catalog ID.
    """
    if not PWC_ID.fullmatch(name):
        return None
    pwcrecord(mount, name)
    return pwcpaper(mount, name)
