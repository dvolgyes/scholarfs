"""``mkdir collections/<name>``: create a collection (D21)."""

from errno import EEXIST, EINVAL

from scholarfs.errors import FsError
from scholarfs.names.collection import problem
from scholarfs.state.change import Action, Change
from scholarfs.state.library import Library
from scholarfs.state.view import View


def create(state: Library, name: str) -> list[Change]:
    """Return the change of ``mkdir collections/<name>``.

    Args:
        state: The current state.
        name: The new collection name.

    Returns:
        One change.

    Raises:
        FsError: ``EINVAL`` for an invalid name; ``EEXIST`` when the name
            shows a collection or one of its views.
    """
    if View.find(name, state):
        raise FsError(EEXIST, f"collections/{name} exists")
    if reason := problem(name):
        raise FsError(EINVAL, f"collections/{name}: {reason}")
    return [Change(Action.CREATE, name)]
