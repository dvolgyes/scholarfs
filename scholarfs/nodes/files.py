"""The regular files at the top of a paper directory."""

from scholarfs.nodes.blob import Blob
from scholarfs.nodes.disk import Disk
from scholarfs.nodes.fetchable import fetchable
from scholarfs.nodes.managed import managed
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.remote import Remote
from scholarfs.store.known import known
from scholarfs.store.snapshots import snapshots


def files(mount: Mount, key: str) -> dict[str, Disk | Blob | Remote]:
    """Return the stored files of ``key``, and stand-ins for missing snapshots.

    A snapshot that is not saved yet is generated from the stub with the
    bytes that ``save`` would write. Managed snapshots are read-only. A PDF
    that is not local is listed from its URL as ``pdf_fetch`` allows.

    Args:
        mount: The mount.
        key: The canonical paper ID.

    Returns:
        The files by name.
    """
    base = mount.layout.papers / key
    home = f"/papers/{key}/"
    found: dict[str, Disk | Blob | Remote] = {}
    if base.is_dir():
        for path in sorted(base.iterdir()):
            if path.is_file() and not path.is_symlink():
                writable = not managed(key, path.name)
                found[path.name] = Disk(path, home + path.name, writable=writable)
    if record := known(mount.layout, key):
        for suffix, (data, _) in snapshots(record).items():
            found.setdefault(key + suffix, Blob(data, home + key + suffix))
        if key + ".pdf" not in found and (remote := fetchable(mount, key, record)):
            found[key + ".pdf"] = remote
    return found
