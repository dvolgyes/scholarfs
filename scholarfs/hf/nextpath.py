"""The request path of a Hub listing's next page."""

from urllib.parse import urlsplit


def nextpath(more: str | None, kind: str) -> str | None:
    """Return the path and query of ``more`` when it continues the ``kind`` listing.

    Args:
        more: The ``rel="next"`` URL from the provider.
        kind: ``models``, ``datasets`` or ``spaces``.

    Returns:
        ``/api/<kind>?<query>``; ``None`` for no link, or a link to another
        host or listing.
    """
    if more is None:
        return None
    parts = urlsplit(more)
    if (parts.scheme, parts.netloc, parts.path) != (
        "https",
        "huggingface.co",
        f"/api/{kind}",
    ):
        return None
    return f"{parts.path}?{parts.query}"
