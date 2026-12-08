"""The callbacks that change the names and metadata of reader files."""

import os
from errno import EROFS

from scholarfs.actions.place import place
from scholarfs.errors import FsError
from scholarfs.fs.files import Files
from scholarfs.fs.guard import Guard
from scholarfs.ondisk import ondisk


class Tree(Files):
    """Adds directories, renames, removals and metadata in ``attachments/``.

    A name outside ``attachments/`` keeps the gestures of ``Writer``.
    """

    def mkdir(self, path: str, mode: int) -> int:
        """Create a directory in ``attachments/``, or apply a gesture.

        Args:
            path: The new directory.
            mode: Unused; modes come from the node layer.

        Returns:
            ``0``.
        """
        with Guard(self.mount.journal, path), ondisk(path):
            target = place(self.mount, path)
            if target is not None:
                target.mkdir(0o755)
                return 0
        return super().mkdir(path, mode)

    def rename(self, old: str, new: str) -> int:
        """Rename in ``attachments/``, commit a scratch file, or apply a gesture.

        A scratch file renamed onto a real name commits its bytes as one
        write of that name.

        Args:
            old: The source path.
            new: The destination path.

        Returns:
            ``0``.

        Raises:
            FsError: ``EROFS`` when only the destination is in ``attachments/``.
        """
        with Guard(self.mount.journal, old), ondisk(old):
            target = place(self.mount, new)
            if target is not None:
                source = self.stored(old)
                if source is None:
                    raise FsError(
                        EROFS, f"{old}: only reader files move into attachments/"
                    )
                source.replace(target)
                return 0
        return super().rename(old, new)

    def unlink(self, path: str) -> int:
        """Remove a scratch file; any other removal follows the gestures.

        Args:
            path: The file or link.

        Returns:
            ``0``.
        """
        with Guard(self.mount.journal, path), ondisk(path):
            file = self.stored(path)
            if file is not None and file.is_relative_to(self.mount.layout.staging):
                file.unlink()
                return 0
        return super().unlink(path)

    def utimens(
        self,
        path: str,
        times: tuple[int, int] | None = None,  # prr: noqa: PRR026
    ) -> int:
        """Set the times of a reader file.

        Args:
            path: The file.
            times: Access and modification time in nanoseconds; ``None`` for now.

        Returns:
            ``0``.

        Raises:
            FsError: ``EROFS`` for anything but a reader file.
        """
        with Guard(self.mount.journal, path), ondisk(path):
            file = self.stored(path)
            if file is None:
                raise FsError(EROFS, f"{path}: only reader files take new times")
            if times is None:
                os.utime(file, follow_symlinks=False)
            else:
                os.utime(file, ns=times, follow_symlinks=False)
            return 0

    def chmod(self, path: str, mode: int) -> int:
        """Accept and ignore a mode change of a reader file.

        Args:
            path: The file.
            mode: Unused.

        Returns:
            ``0``.
        """
        del mode
        return self.accepts(path)

    def chown(self, path: str, uid: int, gid: int) -> int:
        """Accept and ignore an owner change of a reader file.

        Args:
            path: The file.
            uid: Unused.
            gid: Unused.

        Returns:
            ``0``.
        """
        del uid, gid
        return self.accepts(path)

    def accepts(self, path: str) -> int:
        """Return ``0`` for a reader file, whose mode and owner changes are ignored.

        Args:
            path: The file.

        Returns:
            ``0``.

        Raises:
            FsError: ``EROFS`` for anything else.
        """
        with Guard(self.mount.journal, path):
            if self.stored(path):
                return 0
            raise FsError(EROFS, f"{path}: modes and owners are fixed")
