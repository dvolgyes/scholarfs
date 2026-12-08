"""A collection view node."""

from functools import partial

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.member import member
from scholarfs.nodes.members import members
from scholarfs.nodes.mount import Mount
from scholarfs.state.view import View


def view(mount: Mount, shown: View) -> Folder:
    """Return the directory of ``shown``; gestures can add or remove entries."""
    return Folder(
        partial(members, mount, shown),
        writable=True,
        find=partial(member, mount, shown),
    )
