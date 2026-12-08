"""The cached, verified Hub paper record of an arXiv ID."""

from typing import Any

from scholarfs.nodes.hubfile import hubfile
from scholarfs.nodes.mount import Mount
from scholarfs.pwc.saved import saved


def hfmatched(mount: Mount, value: object) -> dict[str, Any] | None:
    """Return the cached Hub record of the arXiv ID ``value``; never sends a request.

    Args:
        mount: The mount.
        value: An arXiv ID from a provider, with or without a version.

    Returns:
        The record; ``None`` without a Hub provider, an arXiv ID or a match.
    """
    path = hubfile(mount, value)
    found = None if path is None else saved(path)
    if found is None or found.data.get("state") != "matched":
        return None
    record: dict[str, Any] = found.data["paper"]
    return record
