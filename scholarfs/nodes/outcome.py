"""The ``results.json`` and ``results.tsv`` bytes of a completed search."""

from scholarfs.disk.dump import dump
from scholarfs.search.snapshot import Snapshot


def outcome(snap: Snapshot, name: str) -> bytes:
    """Return the content of the result file ``name`` of ``snap``."""
    return dump(snap.results()) if name == "results.json" else snap.tsv().encode()
