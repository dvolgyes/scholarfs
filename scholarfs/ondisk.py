"""The errno of a stored-file call, passed to the callback unchanged."""

from collections.abc import Generator
from contextlib import contextmanager

from scholarfs.errors import FsError


@contextmanager
def ondisk(path: str | None) -> Generator[None]:
    """Give a failed call on a reader file the errno that the disk gave.

    Inside ``attachments/`` the mount behaves as the disk, so ``ENOENT``,
    ``EEXIST`` or ``ENOTEMPTY`` reach the reader instead of ``EIO``.

    Args:
        path: The mount path of the callback.

    Yields:
        None: Control to the call.

    Raises:
        FsError: The errno of an ``OSError`` that carries one.
        OSError: One without an errno, unchanged.
    """
    try:
        yield
    except OSError as error:
        if error.errno is None:
            raise
        raise FsError(error.errno, f"{path}: {error.strerror}") from None
