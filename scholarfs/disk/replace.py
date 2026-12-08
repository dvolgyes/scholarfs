"""Atomic replacement of a file."""

import contextlib
import os
import tempfile
from pathlib import Path

from scholarfs.disk.sync import sync


def replace(path: Path, data: bytes) -> None:
    """Write ``data`` to ``path``: temporary file, fsync, rename, fsync of the folder.

    A reader sees the old content or the new content, never a mix. On failure
    the temporary file is removed.

    Args:
        path: The file to replace; its folder is created when absent.
        data: The new content.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    tmp = Path(name)
    with contextlib.ExitStack() as undo:
        undo.callback(tmp.unlink, missing_ok=True)
        with os.fdopen(fd, "wb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        tmp.replace(path)
        undo.pop_all()
    sync(path.parent)
