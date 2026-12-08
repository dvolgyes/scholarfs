"""The bytes of a bibliography outside the mount, named by a new link."""

import os
import stat
from errno import EFBIG, EINVAL

from scholarfs.errors import FsError
from scholarfs.ondisk import ondisk


def outside(path: str, *, limit: int) -> bytes:
    """Return the content of the regular file ``path``.

    The file is opened without blocking, so a FIFO or device cannot stall
    the callback; anything but a regular file is refused.

    Args:
        path: The absolute path.
        limit: The largest size accepted.

    Returns:
        The bytes.

    Raises:
        FsError: ``EINVAL`` for anything but a regular file; ``EFBIG``
            above ``limit``; the errno of a failed open or read.
    """
    with ondisk(path):
        held = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
        if not stat.S_ISREG(os.fstat(held).st_mode):
            os.close(held)
            raise FsError(EINVAL, f"{path}: not a regular file")
        with os.fdopen(held, "rb") as file:
            data = file.read(limit + 1)
    if len(data) > limit:
        raise FsError(EFBIG, f"{path}: a bibliography above {limit} bytes")
    return data
