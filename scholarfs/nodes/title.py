"""The display title of a paper."""

from scholarfs.nodes.mount import Mount
from scholarfs.store.known import known


def title(mount: Mount, key: str) -> str | None:
    """Return the title in the stub of ``key``, or ``None`` while unknown."""
    record = known(mount.layout, key) or {}
    found = record.get("title")
    return found if isinstance(found, str) else None
