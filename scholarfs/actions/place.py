"""Where a file created through the mount is stored."""

import posixpath
from pathlib import Path

from scholarfs.names.scratch import scratch
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.resolve import resolve
from scholarfs.store.staged import staged


def place(mount: Mount, path: str) -> Path | None:
    """Return the stored path of the new file or directory ``path``.

    A scratch name is staged apart from the library; any other name goes
    to the reader directory itself. The directory that holds it exists
    afterwards.

    Args:
        mount: The mount.
        path: The new mount path.

    Returns:
        The stored path; ``None`` where the reader cannot create files.
    """
    folder, name = posixpath.split(path)
    node = resolve(mount, folder)
    if not isinstance(node, Folder) or node.disk is None:
        return None
    patterns = mount.settings.limits.scratch_patterns
    home = (
        staged(mount.layout, node.disk)
        if scratch(name, patterns=patterns)
        else node.disk
    )
    home.mkdir(parents=True, exist_ok=True)
    return home / name
