"""A query directory node (D10)."""

from functools import partial

from scholarfs.nodes.answer import answer
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.probe import probe


def query(mount: Mount, root: str, name: str) -> Folder:
    """Return the directory that the name ``name`` under ``root`` asks for.

    Naming it sends no request; a malformed name gives ``ENOENT`` and a
    log line. It is writable so that ``mv`` of a result reaches the mount.
    """
    mount.memory.searches.peek(root, name)
    return Folder(
        partial(answer, mount, root, name),
        writable=True,
        find=partial(probe, mount, root, name),
    )
