"""An estimate of the memory that the content of an entry holds."""

from pathlib import Path

from scholarfs.nodes.blob import Blob
from scholarfs.nodes.disk import Disk
from scholarfs.nodes.folder import Child, Folder
from scholarfs.nodes.footprint import footprint
from scholarfs.nodes.link import Link
from scholarfs.nodes.remote import Remote


def payload(node: Child) -> int:
    """Return the estimated bytes of the text, data and paths that ``node`` holds."""
    match node:
        case Blob(data=data, home=home):
            return len(data) + len(home or "")
        case Disk(path=path, home=home):
            return footprint(path) + len(home)
        case Folder(disk=Path() as disk):
            return footprint(disk)
        case Link(target=target):
            return len(target)
        case Remote(sources=sources, home=home):
            return len(home) + sum(len(url) for _, url in sources)
    return 0
