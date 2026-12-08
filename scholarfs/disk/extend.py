"""Synced write of complete lines at the committed end of a log."""

import os
from pathlib import Path


def extend(path: Path, end: int, lines: list[bytes]) -> int:
    """Write ``lines`` at offset ``end`` of ``path`` and fsync the file.

    Bytes past ``end``, left by an earlier failed write, are cut first.
    When the write or the fsync fails, the file is cut back to ``end``
    before the error propagates, so no part of the lines stays.

    Args:
        path: The file; created when absent.
        end: The size of the committed part of the file.
        lines: Complete lines, each with its newline.

    Returns:
        The new size of the committed part.

    Raises:
        OSError: When the write or the fsync fails, after the cut.
    """
    data = b"".join(lines)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT, 0o644)
    try:
        try:
            os.ftruncate(fd, end)
            os.lseek(fd, end, os.SEEK_SET)
            view = memoryview(data)
            while view:
                view = view[os.write(fd, view) :]
            os.fsync(fd)
        except OSError:
            os.ftruncate(fd, end)
            os.fsync(fd)
            raise
    finally:
        os.close(fd)
    return end + len(data)
