"""The path component of an arXiv ID."""


def encoded(base: str) -> str:
    """Return ``base`` with ``%`` and ``/`` escaped, so a legacy ID stays one component."""
    return base.replace("%", "%25").replace("/", "%2F")
