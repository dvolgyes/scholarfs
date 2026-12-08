"""The callbacks that replace the PDF or the content Markdown of a paper (D5)."""

import os
import threading
from collections.abc import Callable

from scholarfs.actions.selected import selected
from scholarfs.disk.isfile import isfile
from scholarfs.fs.guard import Guard
from scholarfs.fs.pdfs import Pdfs
from scholarfs.fs.stage import stage
from scholarfs.fs.stat import stat
from scholarfs.fs.swap import Swap
from scholarfs.nodes.disk import Disk
from scholarfs.nodes.mount import Mount
from scholarfs.ondisk import ondisk
from scholarfs.store.select import select


class Documents(Pdfs):
    """Adds the reader's replacement of ``<id>.pdf`` and ``<id>-content.md``.

    A write changes a staged copy. ``flush`` checks the copy and selects it
    for every alias; the previous bytes go to ``versions/``. A scratch file
    renamed onto the name is one replacement.

    :ivar swaps: The open replacements, by handle.
    :ivar latch: Guards ``swaps``.
    """

    swaps: dict[int, Swap]
    latch: threading.Lock

    def __init__(
        self,
        mount: Mount,
        *,
        owner: tuple[int, int],
        mtime: int,
        invalidate: Callable[[str], object],
    ) -> None:
        """Create the callbacks of one mount.

        Args:
            mount: The mount state.
            owner: The user and group IDs that own every entry.
            mtime: The time of generated entries, in nanoseconds.
            invalidate: Makes the kernel drop what it caches for a path.
        """
        super().__init__(mount, owner=owner, mtime=mtime, invalidate=invalidate)
        self.swaps = {}
        self.latch = threading.Lock()

    def getattr(
        self,
        path: str | None,
        fh: int | None = None,  # prr: noqa: PRR026
    ) -> dict[str, int]:
        """Return the attributes of ``path``; a document open for writing shows its staged copy.

        Args:
            path: The path.
            fh: Unused; attributes come from the path.

        Returns:
            The ``stat`` fields.
        """
        with self.latch:
            swap = next((s for s in self.swaps.values() if path in s.aliases), None)
        if swap is None:
            return super().getattr(path, fh)
        with Guard(self.mount.journal, path), ondisk(path):
            node = Disk(swap.file, swap.home, writable=True)
            return stat(node, swap.path, self.owner, self.mtime)

    def open(self, path: str, flags: int) -> int:
        """Open a file; a document opened for writing gets a staged copy.

        Args:
            path: The file.
            flags: The ``open`` flags.

        Returns:
            The new handle.
        """
        if flags & os.O_ACCMODE != os.O_RDONLY:
            with Guard(self.mount.journal, path), ondisk(path):
                if final := selected(self.mount, path):
                    held, file = stage(final, self.mount.layout.staging, flags)
                    fh = self.handles.add((held, False))
                    with self.latch:
                        self.swaps[fh] = Swap(path, final, file)
                    return fh
        return super().open(path, flags)

    def create(
        self,
        path: str,
        mode: int,
        fi: int | None = None,  # prr: noqa: PRR026
    ) -> int:
        """Create a file; a document that is not local yet opens empty.

        Args:
            path: The new file.
            mode: Unused for a document.
            fi: The ``open`` flags (mfusepy).

        Returns:
            The new handle.
        """
        with Guard(self.mount.journal, path):
            found = selected(self.mount, path)
        if found is None:
            return super().create(path, mode, fi)
        return self.open(path, (os.O_WRONLY if fi is None else fi) | os.O_TRUNC)

    def flush(self, path: str | None, fh: int) -> int:
        """Select the staged copy of a document; ``close`` returns the result.

        Args:
            path: Unused; the handle names the file.
            fh: The handle.

        Returns:
            ``0``.
        """
        with self.latch:
            swap = self.swaps.get(fh)
        if swap is not None:
            with Guard(self.mount.journal, path), ondisk(path):
                self.choose(swap)
        return super().flush(path, fh)

    def choose(self, swap: Swap) -> None:
        """Select the bytes of ``swap`` and drop what the kernel caches of the document."""
        with self.mount.locks[swap.final.parent.name]:
            changed = select(self.mount.layout, swap.final, swap.file, source=swap.path)
        if changed:
            for alias in swap.aliases:
                self.invalidate(alias)

    def release(self, path: str | None, fh: int) -> int:
        """Close a file; the staged copy of a document goes.

        Args:
            path: Unused; the handle names the file.
            fh: The handle.

        Returns:
            ``0``.
        """
        with self.latch:
            swap = self.swaps.pop(fh, None)
        code = super().release(path, fh)
        with Guard(self.mount.journal, path), ondisk(path):
            if swap is not None:
                swap.file.unlink(missing_ok=True)
        return code

    def rename(self, old: str, new: str) -> int:
        """Select a scratch file renamed onto a document; other renames pass on.

        Args:
            old: The source path.
            new: The destination path.

        Returns:
            ``0``.
        """
        with Guard(self.mount.journal, old), ondisk(old):
            final = selected(self.mount, new)
            file = None if final is None else self.stored(old)
            staging = self.mount.layout.staging
            if final and file and file.is_relative_to(staging) and isfile(file):
                self.choose(Swap(new, final, file))
                file.unlink()
                return 0
        return super().rename(old, new)

    def utimens(
        self,
        path: str,
        times: tuple[int, int] | None = None,  # prr: noqa: PRR026
    ) -> int:
        """Accept and ignore new times of a document; set those of a reader file.

        Args:
            path: The file.
            times: Access and modification time in nanoseconds; ``None`` for now.

        Returns:
            ``0``.
        """
        with Guard(self.mount.journal, path):
            if selected(self.mount, path):
                return 0
        return super().utimens(path, times)

    def accepts(self, path: str) -> int:
        """Return ``0`` for a document or a reader file, whose mode and owner changes are ignored.

        Args:
            path: The file.

        Returns:
            ``0``.
        """
        with Guard(self.mount.journal, path):
            if selected(self.mount, path):
                return 0
        return super().accepts(path)
