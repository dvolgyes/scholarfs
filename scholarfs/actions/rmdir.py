"""``rmdir``: hide or unlabel an entry, or remove an empty collection."""

from errno import EROFS
from functools import partial

from scholarfs.actions.identify import identify
from scholarfs.actions.parts import parts
from scholarfs.errors import FsError
from scholarfs.nodes.mount import Mount
from scholarfs.state.event import Event
from scholarfs.state.gestures.drop import drop
from scholarfs.state.gestures.remove import remove
from scholarfs.state.view import View


def rmdir(mount: Mount, path: str) -> list[Event]:
    """Apply ``rmdir path``; nothing stored is deleted (D6).

    A directory inside an entry is accepted and ignored, so ``rm -r`` of an
    entry reaches its final ``rmdir``.

    Args:
        mount: The mount.
        path: The directory.

    Returns:
        The committed events; none for an ignored removal.

    Raises:
        FsError: ``EROFS`` for any other directory; the errno of the
            planner.
    """
    state = mount.store.state
    match parts(path):
        case ("collections", name) if name in state.collections:
            return mount.store.commit(partial(drop, name=name))
        case ("collections", folder, name, *rest) if source := View.find(folder, state):
            if rest:
                return []
            paper = identify(mount, name, fetch=False)
            return mount.store.commit(partial(remove, source=source, paper=paper))
    raise FsError(EROFS, f"rmdir {path}: nothing is removed through the mount")
