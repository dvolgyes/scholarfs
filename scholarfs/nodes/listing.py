"""The entries of a physical directory under ``data/``."""

from functools import partial
from pathlib import Path

from scholarfs.nodes.disk import Disk
from scholarfs.nodes.folder import Child, Folder


def listing(path: Path, home: str, *, writable: bool) -> dict[str, Child]:
    """Return the files and subdirectories of ``path``; links are skipped.

    Args:
        path: The directory; an absent one has no entries.
        home: Its mount path in the canonical paper directory.
        writable: Whether the reader may change the entries.

    Returns:
        The entries by name.
    """
    if not path.is_dir():
        return {}
    found: dict[str, Child] = {}
    for item in sorted(path.iterdir()):
        where = f"{home}/{item.name}"
        if item.is_symlink():
            continue
        if item.is_dir():
            rows = partial(listing, item, where, writable=writable)
            found[item.name] = Folder(rows, writable=writable)
        elif item.is_file():
            found[item.name] = Disk(item, where, writable=writable)
    return found
