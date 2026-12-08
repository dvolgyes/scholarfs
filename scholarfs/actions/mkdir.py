"""``mkdir``: create a collection or classify one paper."""

from errno import EROFS
from functools import partial

from scholarfs.actions.identify import identify
from scholarfs.actions.parts import parts
from scholarfs.errors import FsError
from scholarfs.nodes.mount import Mount
from scholarfs.state.event import Event
from scholarfs.state.gestures.classify import classify
from scholarfs.state.gestures.create import create
from scholarfs.state.view import View


def mkdir(mount: Mount, path: str) -> list[Event]:
    """Apply ``mkdir path``.

    ``collections/<name>`` creates a collection. ``<view>/<ref>`` gives
    the paper the label of the view; an unknown reference costs one
    request, made before the commit lock is taken.

    Args:
        mount: The mount.
        path: The new directory.

    Returns:
        The committed events.

    Raises:
        FsError: ``EROFS`` outside these two forms; the errno of the
            planner or the lookup.
    """
    match parts(path):
        case ("collections", name):
            return mount.store.commit(partial(create, name=name))
        case ("collections", folder, name) if dest := View.find(
            folder, mount.store.state
        ):
            paper = identify(mount, name, fetch=True)
            return mount.store.commit(partial(classify, dest=dest, paper=paper))
    raise FsError(EROFS, f"mkdir {path}: not a gesture")
