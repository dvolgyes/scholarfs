"""The regular files at the top of a paper directory."""

from scholarfs.disk.isdir import isdir
from scholarfs.disk.isfile import isfile
from scholarfs.disk.islink import islink
from scholarfs.nodes.blob import Blob
from scholarfs.nodes.disk import Disk
from scholarfs.nodes.managed import managed
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.remote import Remote
from scholarfs.nodes.standins import standins


def files(mount: Mount, key: str) -> dict[str, Disk | Blob | Remote]:
    """Return the stored files of ``key``, and stand-ins for missing generated files.

    Managed snapshots are read-only; ``standins`` describes the rest.

    Args:
        mount: The mount.
        key: The canonical paper ID.

    Returns:
        The files by name.
    """
    base = mount.layout.papers / key
    home = f"/papers/{key}/"
    found: dict[str, Disk | Blob | Remote] = {}
    if isdir(base):
        for path in sorted(base.iterdir()):
            if isfile(path) and not islink(path):
                writable = not managed(key, path.name)
                found[path.name] = Disk(path, home + path.name, writable=writable)
    return found | standins(mount, key, found)
