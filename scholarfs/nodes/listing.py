"""The entries of a physical directory under ``data/``."""

from functools import partial
from pathlib import Path

from scholarfs.disk.isdir import isdir
from scholarfs.disk.isfile import isfile
from scholarfs.disk.islink import islink
from scholarfs.nodes.disk import Disk
from scholarfs.nodes.folder import Child, Folder
from scholarfs.nodes.staging import staging


def listing(
    path: Path, home: str, *, writable: bool, stage: Path | None = None
) -> dict[str, Child]:
    """Return the files and subdirectories of ``path``; links are skipped.

    Args:
        path: The directory; an absent one has no entries.
        home: Its mount path in the canonical paper directory.
        writable: Whether the reader may change the entries, and create new
            ones in each subdirectory.
        stage: The staging directory whose scratch files show here too;
            its subdirectories do not.

    Returns:
        The entries by name.
    """
    found = staging(stage, home)
    if not isdir(path):
        return found
    for item in sorted(path.iterdir()):
        where = f"{home}/{item.name}"
        if islink(item):
            continue
        if isdir(item):
            inner = stage and stage / item.name
            rows = partial(listing, item, where, writable=writable, stage=inner)
            disk = item if writable else None
            found[item.name] = Folder(rows, writable=writable, disk=disk)
        elif isfile(item):
            found[item.name] = Disk(item, where, writable=writable)
    return found
