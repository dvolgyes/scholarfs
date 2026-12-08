"""Whether a path is a regular file."""

import stat
from pathlib import Path

from scholarfs.disk.status import status


def isfile(path: Path) -> bool:
    """Return whether ``path`` is a regular file, following links.

    Errors other than absence raise.
    """
    found = status(path)
    return found is not None and stat.S_ISREG(found.st_mode)
