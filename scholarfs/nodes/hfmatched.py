"""The cached, verified Hub paper record of an arXiv ID."""

from typing import Any

from scholarfs.nodes.mount import Mount
from scholarfs.pwc.saved import saved
from scholarfs.refs.arxiv import arxiv


def hfmatched(mount: Mount, value: object) -> dict[str, Any] | None:
    """Return the cached Hub record of the arXiv ID ``value``; never sends a request.

    Args:
        mount: The mount.
        value: An arXiv ID from a provider, with or without a version.

    Returns:
        The record; ``None`` without a Hub provider, an arXiv ID or a match.
    """
    hub = None if mount.providers is None else mount.providers.hub
    base = arxiv(value) if isinstance(value, str) else None
    if hub is None or base is None:
        return None
    found = saved(hub.paper(base) / "paper.json")
    if found is None or found.data.get("state") != "matched":
        return None
    record: dict[str, Any] = found.data["paper"]
    return record
