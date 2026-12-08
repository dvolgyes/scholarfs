"""The status of a path, with absence as data."""

import os
from errno import EBADF, ELOOP, ENOENT, ENOTDIR
from pathlib import Path

ABSENT = frozenset({ENOENT, ENOTDIR, EBADF, ELOOP})


def status(path: Path, *, follow: bool = True) -> os.stat_result | None:
    """Return the status of ``path``, or ``None`` when it does not exist.

    The errors that mean absence are those that ``pathlib`` ignored up to
    Python 3.13. Any other error, such as a permission error, raises: from
    Python 3.14 on, ``Path.exists`` and its kin return ``False`` instead.

    Args:
        path: The path.
        follow: Whether a final symbolic link is followed.

    Returns:
        The status, or ``None`` when ``path`` is absent.

    Raises:
        OSError: When the status cannot be read for another reason.
    """
    try:
        return path.stat(follow_symlinks=follow)
    except OSError as exc:
        if exc.errno in ABSENT:
            return None
        raise
