"""``mv``: move an entry into a classification directory."""

from scholarfs.state.change import Change
from scholarfs.state.gestures.relabel import relabel
from scholarfs.state.label import Label
from scholarfs.state.library import Library
from scholarfs.state.view import Kind, View


def move(state: Library, source: View | None, dest: View, paper: str) -> list[Change]:
    """Return the changes of moving ``paper`` from ``source`` into ``dest``.

    The destination gets its label. A source in the same collection needs
    no other change. In another collection, a paper leaving the positive or
    recommendation view becomes hidden there, and a paper leaving the
    negative or hidden view loses its label there.

    Args:
        state: The current state.
        source: The view the entry leaves; ``None`` for a generated view,
            which stays unchanged.
        dest: The view that receives the entry.
        paper: The canonical paper ID.

    Returns:
        The changes, destination first.
    """
    changes = relabel(state, dest.collection, paper, dest.target())
    if source is None or source.collection == dest.collection:
        return changes
    left = Label.HIDDEN if source.kind in {Kind.POSITIVE, Kind.RECOMMENDATION} else None
    return changes + relabel(state, source.collection, paper, left)
