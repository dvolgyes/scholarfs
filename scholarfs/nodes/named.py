"""The lookup of one name in a relationship directory."""

from scholarfs.graph.spot import Spot
from scholarfs.nodes.extras import extras
from scholarfs.nodes.folder import Child
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.seek import seek


def named(mount: Mount, key: str, view: str, name: str) -> Child | None:
    """Return the entry ``name`` from the saved page 1; never sends a request."""
    return extras(mount, key, view).get(name) or seek(mount, Spot(key, view), name)
