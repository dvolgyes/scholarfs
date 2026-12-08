"""Whether a paper still lacks one of its fetched files."""

from pathlib import Path

from scholarfs.disk.exists import exists
from scholarfs.store.layout import Layout
from scholarfs.store.manifest import manifest


def owed(layout: Layout, key: str, path: Path) -> bool:
    """Return whether ``path`` of ``key`` is missing and may still be fetched.

    A file that the source does not have, by the manifest, is not owed.

    Args:
        layout: The library paths.
        key: The canonical paper ID.
        path: The file, inside the directory of ``key``.

    Returns:
        Whether a job should fetch it.
    """
    if exists(path):
        return False
    name = path.relative_to(layout.papers / key).as_posix()
    last = manifest(layout, key)["assets"].get(name) or {}
    return last.get("state") != "unavailable"
