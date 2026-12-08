"""The manifest record of a metadata fetch that saved nothing."""

from scholarfs.nodes.mount import Mount
from scholarfs.stamp import stamp
from scholarfs.store.asset import Asset
from scholarfs.store.note import note
from scholarfs.store.save import SOURCE


def missed(mount: Mount, key: str, state: str, reason: str) -> None:
    """Record the outcome of a failed metadata fetch of ``key``.

    A last good snapshot keeps its record, as the PDF fetcher does.

    Args:
        mount: The mount.
        key: The canonical paper ID.
        state: ``failed``, retried at a later mount, or ``unavailable``.
        reason: Why nothing was saved.
    """
    at = stamp(mount.store.clock())
    asset = Asset("semantic-scholar", SOURCE + key, at, "application/json")
    with mount.locks[key]:
        if not mount.layout.file(key, "-metadata.json").exists():
            note(
                mount.layout, key, f"{key}-metadata.json", asset.failure(state, reason)
            )
