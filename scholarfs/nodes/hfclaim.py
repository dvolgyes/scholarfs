"""The lookup of the ``huggingface`` name in a paper directory."""

from scholarfs.nodes.folder import Child
from scholarfs.nodes.hfrecord import hfrecord
from scholarfs.nodes.hftwin import hftwin
from scholarfs.nodes.mount import Mount
from scholarfs.refs.arxiv import arxiv


def hfclaim(mount: Mount, value: object) -> Child | None:
    """Return the ``huggingface`` link of the arXiv ID ``value``, asking the Hub once.

    The verdict is cached, so a later lookup or listing sends no request.

    Args:
        mount: The mount.
        value: An arXiv ID from a provider, with or without a version.

    Returns:
        The link; ``None`` without a Hub provider, an arXiv ID or a match.
    """
    hub = None if mount.providers is None else mount.providers.hub
    base = arxiv(value) if isinstance(value, str) else None
    if hub is None or base is None:
        return None
    hfrecord(mount, base)
    return hftwin(mount, base).get("huggingface")
