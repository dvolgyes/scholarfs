"""A BibTeX drop: give every paper of the file the label of a view (D17)."""

from collections.abc import Iterable

from scholarfs.state.change import Change
from scholarfs.state.gestures.relabel import relabel
from scholarfs.state.library import Library
from scholarfs.state.view import View


def admit(state: Library, dest: View, papers: Iterable[str]) -> list[Change]:
    """Return the changes that give each paper the label of ``dest``.

    Aliases are followed, so two IDs of one paper give one change; a pair
    with the label already gives none.

    Args:
        state: The current state.
        dest: The view that receives the drop.
        papers: S2 paper IDs.

    Returns:
        The changes, in the order of ``papers``.
    """
    label = dest.target()
    return [
        change
        for paper in dict.fromkeys(state.canonical(p) for p in papers)
        for change in relabel(state, dest.collection, paper, label)
    ]
