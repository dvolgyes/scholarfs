"""``ln -s``: link a paper into a classification view."""

import posixpath
from errno import EROFS
from functools import partial

from scholarfs.actions.accept import accept
from scholarfs.actions.identify import identify
from scholarfs.actions.named import named
from scholarfs.actions.outside import outside
from scholarfs.actions.parts import parts
from scholarfs.errors import FsError
from scholarfs.nodes.mount import Mount
from scholarfs.state.event import Event
from scholarfs.state.gestures.move import move
from scholarfs.state.view import View


def symlink(mount: Mount, path: str, target: str) -> tuple[list[Event], str]:
    """Apply ``ln -s target path``.

    A target inside the mount is read from its text, never through the
    mount: its last component names the paper. A target outside the mount
    is a bibliography, imported as a BibTeX drop.

    Args:
        mount: The mount.
        path: The new link.
        target: The text of the link.

    Returns:
        The committed events and the target that the new name shows as a
        link until the kernel looks again.

    Raises:
        FsError: ``EROFS`` outside a classification view; the errno of the
            planner, the lookup or the import.
    """
    point = mount.point.rstrip("/")
    state = mount.store.state
    match parts(path):
        case ("collections", folder, name) if dest := View.find(folder, state):
            if target.startswith("/") and not target.startswith(point + "/"):
                limit = mount.settings.limits.bibtex_max_bytes
                return accept(mount, dest, outside(target, limit=limit)), target
            ref = posixpath.basename(posixpath.normpath(target))
            paper = identify(mount, ref, fetch=True)
            named(mount, name, ref=ref, paper=paper)
            plan = partial(move, source=None, dest=dest, paper=paper)
            return mount.store.commit(plan), f"{point}/papers/{paper}"
    raise FsError(EROFS, f"ln -s {target} {path}: not a gesture")
