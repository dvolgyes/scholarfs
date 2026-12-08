"""A URL without the parts that may hold a secret."""

from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


def bare(url: str) -> str:
    """Return ``url`` without user info, query values or fragment; keys stay."""
    parts = urlsplit(url)
    host = parts.netloc.rpartition("@")[2]
    keys = [(k, "") for k, _ in parse_qsl(parts.query, keep_blank_values=True)]
    return urlunsplit((parts.scheme, host, parts.path, urlencode(keys), ""))
