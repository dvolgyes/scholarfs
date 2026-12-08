"""The entries of a query directory."""

from scholarfs.disk.dump import dump
from scholarfs.nodes.blob import Blob
from scholarfs.nodes.folder import Child
from scholarfs.nodes.hits import hits
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.outcome import outcome


def answer(mount: Mount, root: str, name: str) -> dict[str, Child]:
    """Return the files and entries of a query; runs the search once.

    Args:
        mount: The mount.
        root: The search root.
        name: The query directory name.

    Returns:
        The entries by name.
    """
    snap = mount.memory.searches.get(root, name)
    found: dict[str, Child] = {"status.json": Blob(dump(snap.status()))}
    for file in ("results.json", "results.tsv"):
        found[file] = Blob(outcome(snap, file))
    found |= dict(hits(mount, snap).values())
    return found
