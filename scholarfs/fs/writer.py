"""The callbacks that change labels and collections through the mount."""

import posixpath
from collections.abc import Callable

from scholarfs.actions.changed import changed
from scholarfs.actions.mkdir import mkdir
from scholarfs.jobs.needed import needed
from scholarfs.actions.rename import rename
from scholarfs.actions.rmdir import rmdir
from scholarfs.actions.symlink import symlink
from scholarfs.actions.touched import touched
from scholarfs.actions.unlink import unlink
from scholarfs.fs.fresh import Fresh
from scholarfs.fs.guard import Guard
from scholarfs.fs.reader import Reader
from scholarfs.fs.stat import stat
from scholarfs.nodes.link import Link
from scholarfs.nodes.mount import Mount
from scholarfs.state.event import Event


class Writer(Reader):
    """Adds the gestures to the read callbacks.

    After a commit, the kernel drops its cached attributes and listings of
    each changed collection. The parent of the running request is skipped:
    the kernel holds it, and updates it itself when the request succeeds.

    :ivar invalidate: Makes the kernel drop what it caches for a path.
    :ivar fresh: Names just created by ``symlink``, which read as links.
    """

    invalidate: Callable[[str], object]
    fresh: Fresh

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
        super().__init__(mount, owner=owner, mtime=mtime)
        self.invalidate = invalidate
        self.fresh = Fresh(mount.settings.kernel.entry_timeout)

    def getattr(
        self,
        path: str | None,
        fh: int | None = None,  # prr: noqa: PRR026
    ) -> dict[str, int]:
        """Return the attributes of ``path``; a fresh name reads as a link.

        Args:
            path: The path.
            fh: Unused; attributes come from the path.

        Returns:
            The ``stat`` fields.
        """
        if path is not None and (target := self.fresh.get(path)):
            with Guard(self.mount.journal, path):
                return stat(Link(target), path, self.owner, self.mtime)
        return super().getattr(path, fh)

    def readlink(self, path: str) -> str:
        """Return the target of a link or of a fresh name.

        Args:
            path: The link.

        Returns:
            The absolute target.
        """
        return self.fresh.get(path) or super().readlink(path)

    def mkdir(self, path: str, mode: int) -> int:
        """Create a collection or classify a paper.

        Args:
            path: The new directory.
            mode: Unused; modes come from the node layer.

        Returns:
            ``0``.
        """
        del mode
        with Guard(self.mount.journal, path):
            self.forget(mkdir(self.mount, path), path)
            return 0

    def rmdir(self, path: str) -> int:
        """Hide or unlabel an entry, or remove an empty collection.

        Args:
            path: The directory.

        Returns:
            ``0``.
        """
        with Guard(self.mount.journal, path):
            self.forget(rmdir(self.mount, path), path)
            return 0

    def unlink(self, path: str) -> int:
        """Accept a removal inside an entry; nothing is deleted.

        Args:
            path: The file or link.

        Returns:
            ``0``.
        """
        with Guard(self.mount.journal, path):
            unlink(self.mount, path)
            return 0

    def rename(self, old: str, new: str) -> int:
        """Rename a collection or classify a moved paper.

        Args:
            old: The source path.
            new: The destination path.

        Returns:
            ``0``.
        """
        with Guard(self.mount.journal, old):
            self.forget(rename(self.mount, old, new), old, new)
            return 0

    def symlink(self, target: str, source: str) -> int:
        """Classify the paper that a new link names.

        Args:
            target: The new link (mfusepy order).
            source: The text of the link.

        Returns:
            ``0``.
        """
        with Guard(self.mount.journal, target):
            events, home = symlink(self.mount, target, source)
            self.fresh.add(target, home)
            self.forget(events, target)
            return 0

    def forget(self, events: list[Event], *running: str) -> None:
        """Make the kernel drop its cache of every path that ``events`` change.

        Each changed collection also gets a recommendation refresh after the
        debounce time, and each paper that is positive now gets the jobs of
        its missing files.

        Args:
            events: The committed events.
            *running: The paths of the running request; their parents stay.
        """
        held = {posixpath.dirname(p) for p in running}
        for path in touched(events):
            if path not in held:
                self.invalidate(path)
        for name in changed(events):
            self.mount.background.refresh.touch(name)
        keys = [e.change.paper for e in events if e.change.paper]
        self.mount.background.jobs.add(
            needed(self.mount.layout, self.mount.store.state, keys)
        )
