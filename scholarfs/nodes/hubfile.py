"""The file of the cached Hub verdict of an arXiv ID."""

from pathlib import Path

from scholarfs.nodes.mount import Mount
from scholarfs.refs.arxiv import arxiv


def hubfile(mount: Mount, value: object) -> Path | None:
    """Return the verdict file of the arXiv ID ``value``; ``None`` without a Hub or an ID."""
    hub = None if mount.providers is None else mount.providers.hub
    base = arxiv(value) if isinstance(value, str) else None
    if hub is None or base is None:
        return None
    return hub.paper(base) / "paper.json"
