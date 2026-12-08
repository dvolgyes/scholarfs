"""``rmdir collections/<name>``: remove an empty collection (D21)."""

from errno import ENOENT, ENOTEMPTY

from scholarfs.errors import FsError
from scholarfs.state.change import Action, Change
from scholarfs.state.library import Library


def drop(state: Library, name: str) -> list[Change]:
    """Return the change that removes the collection ``name``.

    Args:
        state: The current state.
        name: The collection.

    Returns:
        One change.

    Raises:
        FsError: ``ENOENT`` when there is no such collection; ``ENOTEMPTY``
            while it holds any label.
    """
    if name not in state.collections:
        raise FsError(ENOENT, f"collections/{name}: no such collection")
    if state.collections[name].papers:
        raise FsError(ENOTEMPTY, f"collections/{name} holds labels")
    return [Change(Action.REMOVE, name)]
