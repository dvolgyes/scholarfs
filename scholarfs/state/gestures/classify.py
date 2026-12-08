"""``mkdir <view>/<ref>``: classify one paper."""

from errno import EEXIST

from scholarfs.errors import FsError
from scholarfs.state.change import Change
from scholarfs.state.gestures.relabel import relabel
from scholarfs.state.library import Library
from scholarfs.state.view import View


def classify(state: Library, dest: View, paper: str) -> list[Change]:
    """Return the changes of ``mkdir dest/<paper>``.

    Args:
        state: The current state.
        dest: The directory that receives the paper.
        paper: The canonical paper ID.

    Returns:
        One change.

    Raises:
        FsError: ``EEXIST`` when the pair has the label already; no event
            is written.
    """
    changes = relabel(state, dest.collection, paper, dest.target())
    if not changes:
        raise FsError(EEXIST, f"{paper} is in {dest.name} already")
    return changes
