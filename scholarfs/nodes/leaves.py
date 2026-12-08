"""The listing of one page of a relationship list."""

from scholarfs.graph.page import page
from scholarfs.graph.spot import Spot
from scholarfs.nodes.folder import Child
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.shown import shown


def leaves(mount: Mount, spot: Spot) -> dict[str, Child]:
    """Return the entries of page ``spot``; requests it when it is not saved or is old."""
    return shown(mount, spot, page(mount, spot))
