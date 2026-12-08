"""One entry of a query directory, found by name."""

from scholarfs.disk.dump import dump
from scholarfs.nodes.blob import Blob
from scholarfs.nodes.folder import Child
from scholarfs.nodes.hits import hits
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.outcome import outcome
from scholarfs.nodes.pick import pick

RESULTS = frozenset({"results.json", "results.tsv"})


def probe(mount: Mount, root: str, name: str, child: str) -> Child | None:
    """Return the entry ``child`` of a query directory, or ``None``.

    ``status.json`` and the result files of a search that has not run cost
    nothing; reading such a result file runs it. A dot name is absent
    without a request. Any other name runs the search once.

    Args:
        mount: The mount.
        root: The search root.
        name: The query directory name.
        child: The entry name.

    Returns:
        The entry, or ``None``.
    """
    searches = mount.memory.searches
    snap = searches.peek(root, name)
    if child == "status.json":
        return Blob(dump(snap.status()))
    if child in RESULTS:
        if snap.state in {"ok", "partial"}:
            return Blob(outcome(snap, child))
        return Blob(make=lambda: outcome(searches.get(root, name), child))
    if child.startswith("."):
        return None
    return pick(hits(mount, searches.get(root, name)), child)
