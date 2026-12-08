"""Durable directory entries."""

import os
from pathlib import Path


def sync(folder: Path) -> None:
    """Flush the directory entry changes of ``folder`` to disk."""
    fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
