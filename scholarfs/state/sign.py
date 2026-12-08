"""The holder record of a library lock (D22)."""

import os
import socket


def sign(fd: int) -> None:
    """Record this process as the holder in the lock file open at ``fd``.

    A daemon signs again after it detaches, because its process ID changed.
    """
    os.ftruncate(fd, 0)
    os.pwrite(fd, f"pid {os.getpid()} on {socket.gethostname()}\n".encode(), 0)
