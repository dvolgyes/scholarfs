"""The credential headers of one PDF request."""

AUTHORIZATION = b"Authorization"


def grants(grant: str | None) -> tuple[tuple[bytes, bytes], ...]:
    """Return the ``Authorization`` header of ``grant``; none for ``None``."""
    return () if grant is None else ((AUTHORIZATION, grant.encode()),)
