"""Stat signatures that change with each change of a file or a directory."""

import os
from collections.abc import Iterable
from pathlib import Path

type Mark = tuple[int, int, int, int] | None


def marks(paths: Iterable[Path]) -> tuple[Mark, ...]:
    """Return the inode, mtime, ctime and size of each path; ``None`` when absent.

    A directory changes its mark when a name in it is added, removed or
    replaced, as an atomic replacement does.
    """
    out: list[Mark] = []
    for path in paths:
        try:
            found = os.lstat(path)
        except FileNotFoundError:
            out.append(None)
            continue
        out.append((found.st_ino, found.st_mtime_ns, found.st_ctime_ns, found.st_size))
    return tuple(out)
