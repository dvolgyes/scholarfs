"""The selected document that a mount path names."""

import posixpath
from pathlib import Path

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.managed import OPEN
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.resolve import resolve


def selected(mount: Mount, path: str) -> Path | None:
    """Return the stored document that a write of ``path`` replaces.

    Those are ``<id>.pdf`` and ``<id>-content.md`` in a canonical or entry
    paper directory, present or not.

    Args:
        mount: The mount.
        path: The mount path.

    Returns:
        The file under ``data/papers/``; ``None`` for any other path.
    """
    folder, name = posixpath.split(path)
    match resolve(mount, folder):
        case Folder(paper=str() as key) if name in [key + suffix for suffix in OPEN]:
            return mount.layout.file(key, name.removeprefix(key))
    return None
