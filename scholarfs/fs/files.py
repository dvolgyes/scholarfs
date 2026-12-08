"""The callbacks that write the bytes of reader files and scratch files."""

import os
from errno import EBADF, EROFS
from pathlib import Path

from scholarfs._vendor.mfusepy import FuseOSError
from scholarfs.actions.backing import backing
from scholarfs.actions.place import place
from scholarfs.disk.isdir import isdir
from scholarfs.errors import FsError
from scholarfs.fs.draft import Draft
from scholarfs.fs.guard import Guard
from scholarfs.fs.writer import Writer
from scholarfs.nodes.resolve import resolve
from scholarfs.ondisk import ondisk

NEW = os.O_CREAT | os.O_CLOEXEC | os.O_NOFOLLOW


class Files(Writer):
    """Adds writes to the files in ``attachments/``.

    A file there behaves as on disk; a scratch file is staged apart from
    the library. Every other file stays read-only.
    """

    def stored(self, path: str) -> Path | None:
        """Return the reader file or directory at ``path``; ``None`` when there is none."""
        return backing(self.mount.layout, resolve(self.mount, path))

    def open(self, path: str, flags: int) -> int:
        """Open a file; only reader and scratch files open for writing.

        An open for reading drops the cached attributes of ``path``. A
        background job, or an open from another alias, can change the size
        that the kernel holds, and the kernel ends reads at that size.

        Args:
            path: The file.
            flags: The ``open`` flags.

        Returns:
            The new handle.

        Raises:
            FsError: ``EROFS`` for a write to any other file.
        """
        if flags & os.O_ACCMODE == os.O_RDONLY:
            handle = super().open(path, flags)
            self.invalidate(path)
            return handle
        with Guard(self.mount.journal, path), ondisk(path):
            file = self.stored(path)
            if file is None or isdir(file):
                raise FsError(EROFS, f"{path}: only reader files can be written")
            held = os.open(file, flags | os.O_CLOEXEC | os.O_NOFOLLOW)
            return self.handles.add((held, False))

    def create(
        self,
        path: str,
        mode: int,
        fi: int | None = None,  # prr: noqa: PRR026
    ) -> int:
        """Create a reader file or a scratch file.

        Args:
            path: The new file.
            mode: Unused; reader files are ``0o644``.
            fi: The ``open`` flags (mfusepy).

        Returns:
            The new handle.

        Raises:
            FsError: ``EROFS`` outside ``attachments/``.
        """
        del mode
        flags = os.O_WRONLY if fi is None else fi
        with Guard(self.mount.journal, path), ondisk(path):
            file = place(self.mount, path)
            if file is None:
                raise FsError(EROFS, f"{path}: files are created only in attachments/")
            held = os.open(file, flags | NEW, 0o644)
            return self.handles.add((held, False))

    def write(self, path: str | None, data: bytes, offset: int, fh: int) -> int:
        """Write to an open file.

        Args:
            path: Unused; the handle names the file.
            data: The bytes.
            offset: The start.
            fh: The handle.

        Returns:
            The count written.

        Raises:
            FuseOSError: ``EBADF`` for a handle that is not open for writing.
        """
        with Guard(self.mount.journal, path), ondisk(path):
            match self.handles.get(fh):
                case (Draft() as draft, _):
                    return draft.write(data, offset)
                case (int() as held, _):
                    return os.pwrite(held, data, offset)
            raise FuseOSError(EBADF)

    def truncate(
        self,
        path: str | None,
        length: int,
        fh: int | None = None,  # prr: noqa: PRR026
    ) -> int:
        """Cut or extend a file to ``length`` bytes.

        Args:
            path: The file, when there is no handle.
            length: The new size.
            fh: The handle, if the file is open.

        Returns:
            ``0``.

        Raises:
            FsError: ``EROFS`` for a file that is not a reader file.
        """
        with Guard(self.mount.journal, path), ondisk(path):
            match None if fh is None else self.handles.get(fh):
                case (Draft() as draft, _):
                    draft.truncate(length)
                    return 0
                case (int() as held, _):
                    os.ftruncate(held, length)
                    return 0
            file = None if path is None else self.stored(path)
            if file is None or isdir(file):
                raise FsError(EROFS, f"{path}: only reader files can be written")
            os.truncate(file, length)
            return 0

    def fsync(self, path: str | None, datasync: int, fh: int) -> int:
        """Write the data of a stored file to disk.

        Args:
            path: Unused; the handle names the file.
            datasync: Whether the metadata may wait.
            fh: The handle.

        Returns:
            ``0``.
        """
        with Guard(self.mount.journal, path), ondisk(path):
            match self.handles.get(fh):
                case (int() as held, _):
                    (os.fdatasync if datasync else os.fsync)(held)
            return 0
