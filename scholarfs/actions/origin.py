"""The classification view that a moved entry leaves."""

from scholarfs.state.library import Library
from scholarfs.state.view import View


def origin(state: Library, names: tuple[str, ...]) -> View | None:
    """Return the view of the entry at ``names``; ``None`` for a generated view."""
    match names:
        case ("collections", folder, _):
            return View.find(folder, state)
    return None
