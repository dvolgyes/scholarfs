"""The listing of ``@page/``."""

from scholarfs.graph.sheets import sheets
from scholarfs.graph.spot import Spot
from scholarfs.nodes.chapter import chapter
from scholarfs.nodes.folder import Child
from scholarfs.nodes.mount import Mount


def paged(mount: Mount, key: str, view: str) -> dict[str, Child]:
    """Return a directory per saved page of ``view`` of ``key``."""
    saved = sheets(mount.layout, key, view)
    return {f"{n:04d}": chapter(mount, Spot(key, view, n)) for n in saved}
