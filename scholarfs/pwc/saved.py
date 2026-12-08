"""The snapshot saved in a cache file."""

import json
from pathlib import Path

from scholarfs.disk.exists import exists
from scholarfs.pwc.snapshot import Snapshot


def saved(path: Path) -> Snapshot | None:
    """Return the snapshot in ``path``; ``None`` when it is absent or damaged."""
    if not exists(path):
        return None
    try:
        found = json.loads(path.read_bytes())
    except ValueError:
        return None
    match found:
        case {"fetched": str() as fetched, "data": dict() as data}:
            return Snapshot(data, fetched)
    return None
