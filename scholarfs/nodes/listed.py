"""The listing of a relationship directory."""

from scholarfs.graph.spot import Spot
from scholarfs.nodes.extras import extras
from scholarfs.nodes.folder import Child
from scholarfs.nodes.leaves import leaves
from scholarfs.nodes.mount import Mount


def listed(mount: Mount, key: str, view: str) -> dict[str, Child]:
    """Return page 1 of ``view`` of ``key``, ``@page/`` and ``status.json``."""
    return leaves(mount, Spot(key, view)) | extras(mount, key, view)
