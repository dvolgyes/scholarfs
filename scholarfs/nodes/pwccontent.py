"""The complete Markdown rendition of a PwC paper, saved once."""

from scholarfs.disk.exists import exists
from scholarfs.disk.replace import replace
from scholarfs.errors import FsError
from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.mount import Mount
from scholarfs.pwc.rendition import rendition


def pwccontent(mount: Mount, key: str) -> bytes:
    """Return the saved rendition of ``key``; read every chunk when none is saved.

    Args:
        mount: The mount.
        key: The PwC catalog ID.

    Returns:
        The Markdown.

    Raises:
        FsError: The failure of a chunk; it answers again without a request
            until ``failure_ttl`` passes.
    """
    own = equipped(mount)
    path = own.places.paper(key) / "content.md"
    with mount.locks[str(path)]:
        if exists(path):
            return path.read_bytes()
        if recent := own.failures.check(str(path)):
            raise FsError(*recent)
        try:
            text = rendition(own.pwc, key).encode()
        except FsError as exc:
            own.failures.add(str(path), exc)
            raise
        replace(path, text)
        return text
