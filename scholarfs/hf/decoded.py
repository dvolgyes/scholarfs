"""The arXiv ID that a path component names."""

from scholarfs.hf.encoded import encoded
from scholarfs.names.unescape import unescape
from scholarfs.refs.arxiv import arxiv


def decoded(name: str) -> str | None:
    """Return the arXiv ID of the component ``name``.

    Only the canonical spelling names a paper: an ID without a version,
    escaped as :func:`encoded` writes it.

    Args:
        name: The path component.

    Returns:
        The arXiv ID, or ``None`` for any other name.
    """
    base = arxiv(unescape(name))
    return base if base is not None and encoded(base) == name else None
