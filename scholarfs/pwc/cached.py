"""A provider answer read from its cache file or fetched again."""

from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from scholarfs.disk.dump import dump
from scholarfs.disk.replace import replace
from scholarfs.errors import FsError
from scholarfs.pwc.saved import saved
from scholarfs.pwc.snapshot import Snapshot
from scholarfs.stamp import stamp


def cached(
    path: Path,
    fetch: Callable[[], dict[str, Any]],
    *,
    now: datetime,
    ttl: float,
) -> Snapshot:
    """Return the snapshot in ``path``, fetched again when older than ``ttl``.

    A failed refresh keeps the saved snapshot and marks it stale.

    Args:
        path: The cache file.
        fetch: Sends the provider request.
        now: The current time.
        ttl: Seconds that a snapshot stays fresh.

    Returns:
        The snapshot.

    Raises:
        FsError: The failure of the fetch when nothing is saved.
    """
    old = saved(path)
    if old and (now - datetime.fromisoformat(old.fetched)).total_seconds() < ttl:
        return old
    try:
        data = fetch()
    except FsError as exc:
        if old is None:
            raise
        return Snapshot(old.data, old.fetched, stale=exc)
    found = Snapshot(data, stamp(now))
    replace(path, dump({"fetched": found.fetched, "data": data}))
    return found
