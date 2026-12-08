"""Whether a path is a symbolic link."""

import stat
from pathlib import Path

from scholarfs.disk.status import status


def islink(path: Path) -> bool:
    """Return whether ``path`` is a symbolic link; errors other than absence raise."""
    found = status(path, follow=False)
    return found is not None and stat.S_ISLNK(found.st_mode)
