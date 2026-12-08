"""The attributes of a node (D3)."""

from stat import S_IFDIR, S_IFLNK, S_IFREG

from scholarfs.fs.ino import ino
from scholarfs.nodes.blob import Blob
from scholarfs.nodes.disk import Disk
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.link import Link
from scholarfs.nodes.node import Node
from scholarfs.nodes.remote import Remote

BLOCK = 128 * 1024


def stat(node: Node, path: str, owner: tuple[int, int], mtime: int) -> dict[str, int]:
    """Return the ``stat`` fields of ``node`` at ``path``.

    A directory or link numbers its own path; a file numbers the path of
    its canonical file, so every alias has the same inode and a link count
    of 2. A stored file reports its size and time on disk.

    Args:
        node: The node.
        path: Its mount path.
        owner: The user and group IDs of the mount.
        mtime: The time of generated entries, in nanoseconds.

    Returns:
        The fields that ``getattr`` returns.
    """
    home: str | None = None
    match node:
        case Folder(writable=writable):
            mode, size, links = S_IFDIR | (0o755 if writable else 0o555), 0, 2
        case Link(target=target):
            mode, size, links = S_IFLNK | 0o777, len(target.encode()), 1
        case Blob(data=data, home=home):
            mode, size, links = S_IFREG | 0o444, len(data), 1 if home is None else 2
        case Disk(path=file, home=home, writable=writable):
            found = file.stat()
            mode, size, links = (
                S_IFREG | (0o644 if writable else 0o444),
                found.st_size,
                2,
            )
            mtime = found.st_mtime_ns
        case Remote(home=home):
            mode, size, links = S_IFREG | 0o444, 0, 2
    return {
        "st_mode": mode,
        "st_ino": ino(home or path),
        "st_nlink": links,
        "st_size": size,
        "st_blocks": (size + 511) // 512,
        "st_blksize": BLOCK,
        "st_uid": owner[0],
        "st_gid": owner[1],
        "st_atime": mtime,
        "st_mtime": mtime,
        "st_ctime": mtime,
    }
