"""``unlink``: accepted and ignored inside an entry, refused elsewhere."""

from errno import EROFS

from scholarfs.actions.parts import parts
from scholarfs.errors import FsError
from scholarfs.nodes.mount import Mount
from scholarfs.state.view import View


def unlink(mount: Mount, path: str) -> None:
    """Apply ``unlink path``; nothing stored is deleted (D6).

    Args:
        mount: The mount.
        path: The file or link.

    Raises:
        FsError: ``EROFS`` outside an entry of a collection view.
    """
    match parts(path):
        case ("collections", folder, _, _, *_) if View.find(folder, mount.store.state):
            return
    raise FsError(EROFS, f"unlink {path}: nothing is removed through the mount")
