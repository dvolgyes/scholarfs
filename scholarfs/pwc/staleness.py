"""Why a snapshot is stale."""

from scholarfs.pwc.snapshot import Snapshot


def staleness(found: Snapshot) -> dict[str, object] | None:
    """Return the errno and reason of the failed refresh; ``None`` for a fresh snapshot."""
    if found.stale is None:
        return None
    return {"errno": found.stale.code, "reason": found.stale.message}
