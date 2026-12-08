"""The rows of a root feed that carry a tag of its kind."""

from typing import Any

from scholarfs.errors import FsError
from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcrecord import pwcrecord
from scholarfs.pwc.patterns import PWC_ID
from scholarfs.pwc.saved import saved

LOOKUPS = 10


def pwcmembers(
    mount: Mount, kind: str, rows: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[str]]:
    """Return the rows with at least one ``kind`` tag, and the unresolved IDs.

    ``list_papers`` rows carry no tags, so the cached record answers; at
    most ten uncached records are requested per listing. A row without a
    record is unresolved and left out until a later listing resolves it.

    Args:
        mount: The mount.
        kind: ``tasks`` or ``methods``.
        rows: The feed rows, in order.

    Returns:
        The kept rows and the unresolved catalog IDs.
    """
    places, budget = equipped(mount).places, LOOKUPS
    kept, unresolved = [], []
    for row in rows:
        key = str(row.get("id"))
        if not PWC_ID.fullmatch(key):
            continue
        record = saved(places.paper(key) / "record.json")
        if record is None and budget > 0:
            budget -= 1
            try:
                record = pwcrecord(mount, key)
            except FsError:
                record = None
        if record is None:
            unresolved.append(key)
        elif (record.data.get("paper") or {}).get(kind):
            kept.append(row)
    return kept, unresolved
