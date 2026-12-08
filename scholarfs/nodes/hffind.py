"""The lookup of a Hub paper by arXiv ID."""

from functools import partial

from scholarfs.hf.decoded import decoded
from scholarfs.nodes.folder import Child, Folder
from scholarfs.nodes.hfentries import hfentries
from scholarfs.nodes.hfrecord import hfrecord
from scholarfs.nodes.mount import Mount


def hffind(mount: Mount, name: str) -> Child | None:
    """Return the directory of the Hub paper ``name``; one request when not cached.

    Args:
        mount: The mount.
        name: The entry name: a canonical, escaped arXiv ID.

    Returns:
        The directory; ``None`` for another name or a paper the Hub lacks.
    """
    base = decoded(name)
    if base is None or hfrecord(mount, base).data["state"] != "matched":
        return None
    return Folder(partial(hfentries, mount, base))
