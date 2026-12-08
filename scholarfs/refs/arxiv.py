"""The base arXiv ID of a provider value."""

from scholarfs.refs.parse import parse


def arxiv(value: str | None) -> str | None:
    """Return ``value`` as an arXiv ID without a version.

    Args:
        value: An arXiv ID from a provider, with or without a version.

    Returns:
        The ID, or ``None`` when ``value`` is absent or malformed.
    """
    found = parse(f"ARXIV:{value}") if value else None
    return found.split(":", 1)[1] if found else None
