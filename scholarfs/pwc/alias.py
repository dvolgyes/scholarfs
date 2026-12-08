"""The directory name of a PwC task or method."""

from scholarfs.pwc.feeds import FEEDS


def alias(slug: str, key: str) -> str:
    """Return ``slug``; a slug that is a feed name gets ``~<id>``."""
    return f"{slug}~{key}" if slug in FEEDS else slug
