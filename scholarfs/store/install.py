"""The atomic copy of new bytes onto a selected document."""

import contextlib
import os
import shutil
import tempfile
from pathlib import Path

from scholarfs.disk.sync import sync


def install(file: Path, final: Path, staging: Path) -> None:
    """Copy ``file`` onto ``final``: a copy in ``staging``, fsync, rename, fsync.

    ``file`` stays, so a handle open on it can still write. ``staging`` is
    on the volume of ``final``. The directory of ``final`` is created when
    absent.

    Args:
        file: The new bytes.
        final: The selected document.
        staging: The directory of the copy.
    """
    final.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=staging, prefix=f"{final.name}.")
    copy = Path(name)
    with contextlib.ExitStack() as undo:
        undo.callback(copy.unlink, missing_ok=True)
        with os.fdopen(fd, "wb") as out, file.open("rb") as source:
            shutil.copyfileobj(source, out)
            out.flush()
            os.fsync(out.fileno())
        copy.replace(final)
    sync(final.parent)
