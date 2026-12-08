"""The callback that saves a remote-only PDF at its first open (D5)."""

import os

from scholarfs.fs.editor import Editor
from scholarfs.fs.guard import Guard
from scholarfs.nodes.remote import Remote
from scholarfs.nodes.resolve import resolve


class Pdfs(Editor):
    """Adds the download of a listed PDF that is not local yet."""

    def open(self, path: str, flags: int) -> int:
        """Open a file; a remote-only PDF opened for reading is downloaded first.

        The handle uses direct I/O. The kernel drops the cached attributes
        of the opened path and of the canonical path, so ``fstat`` after
        ``open`` sees the saved length. An open for writing never fetches.

        Args:
            path: The file.
            flags: The ``open`` flags.

        Returns:
            The new handle.
        """
        if flags & os.O_ACCMODE == os.O_RDONLY:
            with Guard(self.mount.journal, path):
                node = resolve(self.mount, path)
                if isinstance(node, Remote):
                    file = self.mount.pdfs.get(self.mount.layout, node)
                    held = os.open(file, os.O_RDONLY | os.O_CLOEXEC)
                    for alias in dict.fromkeys((path, node.home)):
                        self.invalidate(alias)
                    return self.handles.add((held, True))
        return super().open(path, flags)
