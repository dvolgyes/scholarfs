"""``mv collections/<old> collections/<new>``: rename a collection (D21)."""

from errno import EEXIST, EINVAL, EROFS

from scholarfs.errors import FsError
from scholarfs.names.collection import problem
from scholarfs.state.change import Action, Change
from scholarfs.state.library import Library
from scholarfs.state.view import View


def retitle(state: Library, old: str, new: str) -> list[Change]:
    """Return the change that renames the collection ``old`` to ``new``.

    Args:
        state: The current state.
        old: The current name.
        new: The new name.

    Returns:
        One change; none when the names are equal.

    Raises:
        FsError: ``EROFS`` when ``old`` is a sibling view, not a collection;
            ``EINVAL`` for an invalid new name; ``EEXIST`` when the new name
            shows another collection or view.
    """
    if old not in state.collections:
        raise FsError(EROFS, f"collections/{old}: only a collection can be renamed")
    if old == new:
        return []
    if View.find(new, state):
        raise FsError(EEXIST, f"collections/{new} exists")
    if reason := problem(new):
        raise FsError(EINVAL, f"collections/{new}: {reason}")
    return [Change(Action.RENAME, old, None, old, new)]
