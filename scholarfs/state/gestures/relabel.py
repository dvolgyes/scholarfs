"""The change that gives one pair a label."""

from scholarfs.state.change import Action, Change
from scholarfs.state.label import Label
from scholarfs.state.library import Library


def relabel(
    state: Library, collection: str, paper: str, label: Label | None
) -> list[Change]:
    """Return the change that gives the pair ``label``.

    Args:
        state: The current state.
        collection: The collection.
        paper: The paper.
        label: The new label; ``None`` clears it.

    Returns:
        One change, or none when the pair has the label already.
    """
    old = state.label(collection, paper)
    if old == label:
        return []
    return [
        Change(
            Action.CLASSIFY, collection, paper, old and str(old), label and str(label)
        )
    ]
