"""The staged copy that a write of a selected document changes."""

import os
import shutil
import tempfile
from pathlib import Path

from scholarfs.disk.isfile import isfile


def stage(final: Path, staging: Path, flags: int) -> tuple[int, Path]:
    """Return a descriptor open with ``flags`` on a new copy of ``final``.

    The copy starts empty when ``flags`` truncate or ``final`` is absent.

    Args:
        final: The selected document.
        staging: The directory of the copy.
        flags: The ``open`` flags; only the access mode and append count.

    Returns:
        The descriptor and the copy.
    """
    staging.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=staging, prefix=f"{final.name}.")
    os.close(fd)
    file = Path(name)
    if not flags & os.O_TRUNC and isfile(final):
        shutil.copyfile(final, file)
    held = os.open(file, flags & (os.O_ACCMODE | os.O_APPEND) | os.O_CLOEXEC)
    return held, file
