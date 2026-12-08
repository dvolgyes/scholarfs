"""The callbacks that import a BibTeX file written into a classification view."""

import threading
from collections.abc import Callable
from stat import S_IFREG

from scholarfs.actions.accept import accept
from scholarfs.actions.parts import parts
from scholarfs.fs.draft import Draft
from scholarfs.fs.guard import Guard
from scholarfs.fs.stat import stat
from scholarfs.fs.tree import Tree
from scholarfs.nodes.blob import Blob
from scholarfs.nodes.mount import Mount
from scholarfs.state.view import View


class Editor(Tree):
    """Adds BibTeX drops to the reader files.

    A file written into a classification view is a drop: it is imported
    when it is closed and is not kept.

    :ivar drafts: The drops open now, by mount path.
    :ivar mutex: Guards ``drafts``; not ``lock``, which names a callback.
    """

    drafts: dict[str, Draft]
    mutex: threading.Lock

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
        self.drafts = {}
        self.mutex = threading.Lock()

    def draft(self, path: str | None) -> Draft | None:
        """Return the drop open at ``path``, if any."""
        with self.mutex:
            return self.drafts.get(path) if path else None

    def getattr(
        self,
        path: str | None,
        fh: int | None = None,  # prr: noqa: PRR026
    ) -> dict[str, int]:
        """Return the attributes of ``path``; an open drop is a regular file.

        Args:
            path: The path.
            fh: Unused; attributes come from the path.

        Returns:
            The ``stat`` fields.
        """
        if draft := self.draft(path):
            attrs = stat(Blob(bytes(draft.data)), draft.path, self.owner, self.mtime)
            return attrs | {"st_mode": S_IFREG | 0o644}
        return super().getattr(path, fh)

    def create(
        self,
        path: str,
        mode: int,
        fi: int | None = None,  # prr: noqa: PRR026
    ) -> int:
        """Start a drop in a classification view; elsewhere create a reader file.

        Args:
            path: The new file.
            mode: The mode, for a reader file.
            fi: The ``open`` flags (mfusepy).

        Returns:
            The new handle.
        """
        with Guard(self.mount.journal, path):
            match parts(path):
                case ("collections", folder, _) if dest := View.find(
                    folder, self.mount.store.state
                ):
                    dest.target()
                    limit = self.mount.settings.limits.bibtex_max_bytes
                    draft = Draft(dest, path, limit=limit)
                    with self.mutex:
                        self.drafts[path] = draft
                    return self.handles.add((draft, False))
        return super().create(path, mode, fi)

    def flush(self, path: str | None, fh: int) -> int:
        """Import a drop; ``close`` returns the result.

        Args:
            path: Unused; the handle names the file.
            fh: The handle.

        Returns:
            ``0``.
        """
        with Guard(self.mount.journal, path):
            match self.handles.get(fh):
                case (Draft() as draft, _) if (data := draft.take()) is not None:
                    self.forget(accept(self.mount, draft.dest, data))
                    draft.settle(data)
            return 0

    def release(self, path: str | None, fh: int) -> int:
        """Close a file; a drop is discarded.

        Args:
            path: Unused; the handle names the file.
            fh: The handle.

        Returns:
            ``0``.
        """
        match self.handles.get(fh):
            case (Draft() as draft, _):
                with self.mutex:
                    if self.drafts.get(draft.path) is draft:
                        del self.drafts[draft.path]
        return super().release(path, fh)

    def utimens(
        self,
        path: str,
        times: tuple[int, int] | None = None,  # prr: noqa: PRR026
    ) -> int:
        """Accept and ignore new times of a drop; set those of a reader file.

        Args:
            path: The file.
            times: Access and modification time in nanoseconds; ``None`` for now.

        Returns:
            ``0``.
        """
        return 0 if self.draft(path) else super().utimens(path, times)

    def accepts(self, path: str) -> int:
        """Return ``0`` for a drop or a reader file, whose mode and owner changes are ignored.

        Args:
            path: The file.

        Returns:
            ``0``.
        """
        return 0 if self.draft(path) else super().accepts(path)
