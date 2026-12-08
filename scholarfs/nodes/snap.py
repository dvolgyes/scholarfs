"""A provider snapshot behind the locks, failure memo and journal of a mount."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from scholarfs.errors import FsError
from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.mount import Mount
from scholarfs.pwc.cached import cached
from scholarfs.pwc.saved import saved
from scholarfs.pwc.snapshot import Snapshot

HOST = "paperswithcode.co"


def snap(
    mount: Mount,
    path: Path,
    fetch: Callable[[], dict[str, Any]],
    *,
    where: str,
    ttl: float | None = None,
    host: str = HOST,
) -> Snapshot:
    """Return the snapshot in ``path``; fetch it when absent or older than ``ttl``.

    One fetch runs per file at a time. After a failure, the saved
    snapshot, or the failure, answers without a request until
    ``failure_ttl`` passes. A kept stale snapshot is journaled.

    Args:
        mount: The mount.
        path: The cache file.
        fetch: Sends the provider requests.
        where: The mount path, for the journal.
        ttl: Seconds that a snapshot stays fresh; ``graph_ttl`` by default.
        host: The provider, for the journal.

    Returns:
        The snapshot.

    Raises:
        FsError: The failure, when nothing is saved.
    """
    own, name = equipped(mount), str(path)
    with mount.locks[name]:
        old = saved(path)
        if recent := own.failures.check(name):
            if old is None:
                raise FsError(*recent)
            return Snapshot(old.data, old.fetched, stale=FsError(*recent))
        try:
            found = cached(
                path,
                fetch,
                now=mount.store.clock(),
                ttl=mount.settings.limits.graph_ttl if ttl is None else ttl,
            )
        except FsError as exc:
            own.failures.add(name, exc)
            raise
    if found.stale:
        own.failures.add(name, found.stale)
        message = f"kept the snapshot of {found.fetched}: {found.stale.message}"
        mount.journal.add(where, found.stale.code, message, provider=host)
    return found
