"""Synced append of complete lines."""

import os
from pathlib import Path


def append(path: Path, lines: list[bytes]) -> None:
    """Append ``lines`` to ``path`` in one write and fsync the file.

    Args:
        path: The file; created when absent.
        lines: Complete lines, each with its newline.
    """
    with path.open("ab") as out:
        out.write(b"".join(lines))
        out.flush()
        os.fsync(out.fileno())
