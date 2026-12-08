"""The callbacks that read the mount."""

import os
from errno import EBADF, EINVAL, EISDIR, ENOTDIR, EROFS
from typing import ClassVar

from scholarfs._vendor.mfusepy import FuseOSError, Operations
from scholarfs.fs.draft import Draft
from scholarfs.fs.guard import Guard
from scholarfs.fs.handles import Handles
from scholarfs.fs.stat import stat
from scholarfs.nodes.blob import Blob
from scholarfs.nodes.disk import Disk
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.link import Link
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.resolve import resolve

type Entry = tuple[str, dict[str, int], int]
type Held = tuple[bytes | int | Draft, bool]


class Reader(Operations):  # type: ignore[misc]
    """Resolves each path through the node layer and serves its bytes.

    After ``open``, ``read`` uses the handle and never resolves the path
    again: a generated file keeps its bytes, a stored file its descriptor.

    :ivar use_ns: Times are integer nanoseconds (mfusepy).
    :ivar flag_nullpath_ok: Callbacks by handle accept no path (mfusepy).
    :ivar use_readdir_plus: Listings carry complete attributes (mfusepy).
    :ivar mount: The mount state.
    :ivar handles: Open files: bytes, the descriptor of a stored file or a
        BibTeX drop, and whether reads skip the page cache.
    :ivar owner: The user and group IDs that own every entry.
    :ivar mtime: The time of generated entries, in nanoseconds.
    """

    use_ns: ClassVar[bool] = True
    flag_nullpath_ok: ClassVar[bool] = True
    use_readdir_plus: ClassVar[bool] = True
    mount: Mount
    handles: Handles[Held]
    owner: tuple[int, int]
    mtime: int

    def __init__(self, mount: Mount, *, owner: tuple[int, int], mtime: int) -> None:
        """Create the callbacks of one mount.

        Args:
            mount: The mount state.
            owner: The user and group IDs that own every entry.
            mtime: The time of generated entries, in nanoseconds.
        """
        self.mount = mount
        self.handles = Handles()
        self.owner = owner
        self.mtime = mtime

    def getattr(
        self,
        path: str | None,
        fh: int | None = None,  # prr: noqa: PRR026
    ) -> dict[str, int]:
        """Return the attributes of ``path``.

        Args:
            path: The path.
            fh: Unused; attributes come from the path.

        Returns:
            The ``stat`` fields.

        Raises:
            FuseOSError: ``EBADF`` without a path; the errno of the lookup.
        """
        del fh
        with Guard(self.mount.journal, path):
            if path is None:
                raise FuseOSError(EBADF)
            return stat(resolve(self.mount, path), path, self.owner, self.mtime)

    def readdir(self, path: str, fh: int | None) -> list[Entry]:
        """Return every entry of a directory with its attributes.

        Args:
            path: The directory.
            fh: Unused; directories have no handles.

        Returns:
            Name, attributes and offset 0 of each entry.

        Raises:
            FuseOSError: ``ENOTDIR`` for a file; the errno of the lookup.
        """
        del fh
        with Guard(self.mount.journal, path):
            node = resolve(self.mount, path)
            if not isinstance(node, Folder):
                raise FuseOSError(ENOTDIR)
            base = path.rstrip("/")
            entries: list[Entry] = [
                (".", stat(node, path, self.owner, self.mtime), 0),
                ("..", {"st_mode": 0o040555}, 0),
            ]
            for name, child in node.children().items():
                attrs = stat(child, f"{base}/{name}", self.owner, self.mtime)
                entries.append((name, attrs, 0))
            return entries

    def readlink(self, path: str) -> str:
        """Return the target of a link, under the current mountpoint.

        Args:
            path: The link.

        Returns:
            The absolute target.

        Raises:
            FuseOSError: ``EINVAL`` when ``path`` is not a link.
        """
        with Guard(self.mount.journal, path):
            node = resolve(self.mount, path)
            if not isinstance(node, Link):
                raise FuseOSError(EINVAL)
            return node.target

    def open(self, path: str, flags: int) -> int:
        """Open a file for reading.

        Args:
            path: The file.
            flags: The ``open`` flags.

        Returns:
            The new handle.

        Raises:
            FuseOSError: ``EISDIR`` for a directory; ``EROFS`` for a write;
                the errno of the lookup.
        """
        with Guard(self.mount.journal, path):
            node = resolve(self.mount, path)
            if flags & os.O_ACCMODE != os.O_RDONLY:
                raise FuseOSError(EROFS)
            match node:
                case Blob(make=None, data=data):
                    return self.handles.add((data, False))
                case Blob(make=make) if make is not None:
                    return self.handles.add((make(), True))
                case Disk(path=file):
                    held = os.open(file, os.O_RDONLY | os.O_CLOEXEC)
                    return self.handles.add((held, file.suffix == ".pdf"))
                case _:
                    raise FuseOSError(EISDIR)

    def direct(self, fh: int) -> bool:
        """Return whether reads of an open file skip the page cache.

        A file made at open, whose size the kernel cannot know, and a PDF
        use direct I/O.
        """
        held = self.handles.get(fh)
        return held is not None and held[1]

    def read(self, path: str | None, size: int, offset: int, fh: int) -> bytes:
        """Return up to ``size`` bytes at ``offset`` of an open file.

        Args:
            path: Unused; the handle names the file.
            size: The most bytes.
            offset: The start.
            fh: The handle.

        Returns:
            The bytes; empty at the end.

        Raises:
            FuseOSError: ``EBADF`` for a handle that is not open.
        """
        with Guard(self.mount.journal, path):
            held = self.handles.get(fh)
            if held is None:
                raise FuseOSError(EBADF)
            match held[0]:
                case bytes() as data:
                    return data[offset : offset + size]
                case Draft(data=data):
                    return bytes(data[offset : offset + size])
                case descriptor:
                    return os.pread(descriptor, size, offset)

    def release(self, path: str | None, fh: int) -> int:
        """Close an open file.

        Args:
            path: Unused.
            fh: The handle.

        Returns:
            ``0``.
        """
        with Guard(self.mount.journal, path):
            held = self.handles.drop(fh)
            if held is not None and isinstance(held[0], int):
                os.close(held[0])
            return 0

    def statfs(self, path: str) -> dict[str, int]:
        """Return the free space of the volume that holds ``data/``.

        Args:
            path: Unused.

        Returns:
            The ``statvfs`` fields.
        """
        with Guard(self.mount.journal, path):
            found = os.statvfs(self.mount.layout.data)
            names = (
                "bsize",
                "frsize",
                "blocks",
                "bfree",
                "bavail",
                "files",
                "ffree",
                "favail",
                "namemax",
            )
            return {f"f_{n}": getattr(found, f"f_{n}") for n in names}
