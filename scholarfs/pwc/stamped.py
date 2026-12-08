"""The JSON file form of a snapshot."""

from scholarfs.disk.dump import dump
from scholarfs.pwc.snapshot import Snapshot


def stamped(snapshot: Snapshot, source: str) -> bytes:
    """Return the snapshot data with its fetch time, source and any stale reason."""
    found = snapshot.data | {"fetched": snapshot.fetched, "source": source}
    if snapshot.stale:
        found |= {
            "stale": {"errno": snapshot.stale.code, "reason": snapshot.stale.message}
        }
    return dump(found)
