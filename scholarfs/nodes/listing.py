"""The entries of a physical directory under ``data/``."""

from functools import partial
from pathlib import Path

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
    if not path.is_dir():
        return found
    for item in sorted(path.iterdir()):
        where = f"{home}/{item.name}"
        if item.is_symlink():
            continue
        if item.is_dir():
            inner = stage and stage / item.name
            rows = partial(listing, item, where, writable=writable, stage=inner)
            disk = item if writable else None
            found[item.name] = Folder(rows, writable=writable, disk=disk)
        elif item.is_file():
            found[item.name] = Disk(item, where, writable=writable)
    return found
