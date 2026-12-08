"""The exclusive lock of a library, with the name of its holder (D22)."""

import fcntl
import os
import socket
from pathlib import Path

from scholarfs.state.failure import LibraryError


def lock(root: Path) -> int:
    """Take the lock on ``root/.lock`` and record this process as the holder.

    The file is not truncated before the lock is held, so a refused mount
    changes no file.

    Args:
        root: The ``data/`` directory.

    Returns:
        The descriptor that holds the lock; closing it releases the lock.

    Raises:
        LibraryError: When another process holds the lock; names the holder.
    """
    path = root / ".lock"
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        holder = path.read_text(errors="replace").strip() or "an unknown process"
        raise LibraryError(f"{root} is in use by {holder}") from None
    os.ftruncate(fd, 0)
    os.write(fd, f"pid {os.getpid()} on {socket.gethostname()}\n".encode())
    return fd
