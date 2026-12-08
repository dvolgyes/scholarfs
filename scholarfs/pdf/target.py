"""The URLs that a PDF fetch may request (D18)."""

import httpx2

SCHEMES = frozenset({"http", "https"})


def target(text: str) -> httpx2.URL | None:
    """Return ``text`` as a URL that a PDF fetch may request; ``None`` when policy refuses it.

    Only absolute ``http`` and ``https`` URLs with a host and without user
    information pass: a fetch sends no credentials.
    """
    try:
        url = httpx2.URL(text)
    except httpx2.InvalidURL:
        return None
    if url.scheme not in SCHEMES or not url.host or url.userinfo:
        return None
    return url
