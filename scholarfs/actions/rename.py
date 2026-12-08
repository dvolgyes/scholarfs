"""``mv``: rename a collection or move an entry into a classification view."""

from errno import EROFS
from functools import partial

from scholarfs.actions.identify import identify
from scholarfs.actions.named import named
from scholarfs.actions.origin import origin
from scholarfs.actions.parts import parts
from scholarfs.errors import FsError
from scholarfs.nodes.mount import Mount
from scholarfs.refs.reference import reference
from scholarfs.state.event import Event
from scholarfs.state.gestures.move import move
from scholarfs.state.gestures.retitle import retitle
from scholarfs.state.view import View


def rename(mount: Mount, old: str, new: str) -> list[Event]:
    """Apply ``mv old new``.

    A move between ``collections/<a>`` and ``collections/<b>`` renames a
    collection. A move of an entry into a classification view sets its
    label; leaving a view of another collection changes the label there,
    and leaving a generated view changes nothing there.

    Args:
        mount: The mount.
        old: The source path.
        new: The destination path.

    Returns:
        The committed events.

    Raises:
        FsError: ``EROFS`` for any other move; the errno of the planner or
            the lookup.
    """
    state = mount.store.state
    match parts(old), parts(new):
        case ("collections", a), ("collections", b):
            return mount.store.commit(partial(retitle, old=a, new=b))
        case (*_, ref), ("collections", folder, name) if (
            dest := View.find(folder, state)
        ) and reference(ref):
            paper = identify(mount, ref, fetch=True)
            named(mount, name, ref=ref, paper=paper)
            source = origin(state, parts(old))
            return mount.store.commit(
                partial(move, source=source, dest=dest, paper=paper)
            )
    raise FsError(EROFS, f"mv {old} {new}: not a gesture")
