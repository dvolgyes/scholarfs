"""The bytes of a BibTeX drop while its file is open."""

import threading
from errno import EFBIG

from scholarfs.errors import FsError
from scholarfs.state.view import View


class Draft:
    """A file written into a classification view; imported when it is closed.

    :ivar dest: The view that receives the drop.
    :ivar path: The mount path of the file.
    :ivar limit: The largest size accepted.
    :ivar data: The bytes written so far.
    :ivar dirty: Whether the bytes changed since the last import.
    :ivar lock: Guards ``data`` and ``dirty``.
    """

    dest: View
    path: str
    limit: int
    data: bytearray
    dirty: bool
    lock: threading.Lock

    def __init__(self, dest: View, path: str, *, limit: int) -> None:
        """Start an empty file; it is imported even if nothing is written.

        Args:
            dest: The view that receives the drop.
            path: The mount path of the file.
            limit: The largest size accepted.
        """
        self.dest = dest
        self.path = path
        self.limit = limit
        self.data = bytearray()
        self.dirty = True
        self.lock = threading.Lock()

    def write(self, data: bytes, offset: int) -> int:
        """Write ``data`` at ``offset``; a gap reads as zero bytes.

        Args:
            data: The bytes.
            offset: The start.

        Returns:
            The count written.

        Raises:
            FsError: ``EFBIG`` past the limit.
        """
        end = offset + len(data)
        if end > self.limit:
            raise FsError(
                EFBIG, f"{self.path}: a bibliography above {self.limit} bytes"
            )
        with self.lock:
            if end > len(self.data):
                self.data.extend(bytes(end - len(self.data)))
            self.data[offset:end] = data
            self.dirty = True
        return len(data)

    def truncate(self, length: int) -> None:
        """Cut or extend the file to ``length`` bytes.

        Args:
            length: The new size.

        Raises:
            FsError: ``EFBIG`` past the limit.
        """
        if length > self.limit:
            raise FsError(
                EFBIG, f"{self.path}: a bibliography above {self.limit} bytes"
            )
        with self.lock:
            del self.data[length:]
            self.data.extend(bytes(length - len(self.data)))
            self.dirty = True

    def take(self) -> bytes | None:
        """Return the bytes to import; ``None`` when they were imported already."""
        with self.lock:
            return bytes(self.data) if self.dirty else None

    def settle(self, data: bytes) -> None:
        """Mark ``data`` imported, unless the file changed since it was taken."""
        with self.lock:
            if self.data == data:
                self.dirty = False
