"""The lookup of one name on a page of a relationship list."""

from scholarfs.graph.sheet import Sheet
from scholarfs.graph.spot import Spot
from scholarfs.nodes.folder import Child
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.shown import shown


def seek(mount: Mount, spot: Spot, name: str) -> Child | None:
    """Return the entry ``name`` of the saved page ``spot``; never sends a request."""
    return shown(mount, spot, Sheet.load(spot.path(mount.layout))).get(name)
