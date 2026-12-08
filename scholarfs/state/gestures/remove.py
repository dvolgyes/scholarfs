"""``rmdir <view>/<entry>``: hide or unlabel one paper."""

from errno import ENOENT

from scholarfs.errors import FsError
from scholarfs.state.change import Change
from scholarfs.state.gestures.relabel import relabel
from scholarfs.state.label import Label
from scholarfs.state.library import Library
from scholarfs.state.view import Kind, View


def remove(state: Library, source: View, paper: str) -> list[Change]:
    """Return the changes of ``rmdir source/<paper>``.

    A paper removed from the positive or recommendation view becomes hidden;
    one removed from the negative or hidden view loses its label.

    Args:
        state: The current state.
        source: The view that shows the entry.
        paper: The canonical paper ID.

    Returns:
        The changes.

    Raises:
        FsError: ``ENOENT`` when ``source`` is a label view that does not
            show ``paper``.
    """
    if (
        source.label is not None
        and state.label(source.collection, paper) != source.label
    ):
        raise FsError(ENOENT, f"{paper} is not in {source.name}")
    left = Label.HIDDEN if source.kind in {Kind.POSITIVE, Kind.RECOMMENDATION} else None
    return relabel(state, source.collection, paper, left)
