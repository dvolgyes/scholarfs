"""The ``paperswithcode`` link of an S2 paper directory, from the match index."""

from scholarfs.nodes.folder import Child
from scholarfs.nodes.link import Link
from scholarfs.nodes.mount import Mount


def twin(mount: Mount, key: str) -> dict[str, Child]:
    """Return ``{"paperswithcode": link}`` for a matched paper; never sends a request."""
    if mount.providers is None:
        return {}
    row = mount.providers.matches.s2(key)
    if row is None or row["state"] != "matched":
        return {}
    return {
        "paperswithcode": Link(f"{mount.point}/paperswithcode.co/papers/{row['pwc']}")
    }
