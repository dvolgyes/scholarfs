"""The components of a mount path."""

from pathlib import PurePosixPath


def parts(path: str) -> tuple[str, ...]:
    """Return the components of the absolute mount path ``path``, without the root."""
    return PurePosixPath(path).parts[1:]
