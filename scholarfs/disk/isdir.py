"""Whether a path is a directory."""

import stat
from pathlib import Path

from scholarfs.disk.status import status


def isdir(path: Path) -> bool:
    """Return whether ``path`` is a directory, following links.

    Errors other than absence raise.
    """
    found = status(path)
    return found is not None and stat.S_ISDIR(found.st_mode)
