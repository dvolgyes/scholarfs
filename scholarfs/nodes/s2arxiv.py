"""The arXiv ID of a saved S2 paper."""

from scholarfs.nodes.mount import Mount
from scholarfs.store.known import known


def s2arxiv(mount: Mount, key: str) -> str | None:
    """Return the ``ArXiv`` external ID in the saved stub of ``key``; never sends a request."""
    found = ((known(mount.layout, key) or {}).get("externalIds") or {}).get("ArXiv")
    return found if isinstance(found, str) else None
