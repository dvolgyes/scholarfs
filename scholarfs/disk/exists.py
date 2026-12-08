"""Whether a path exists."""

from pathlib import Path

from scholarfs.disk.status import status


def exists(path: Path) -> bool:
    """Return whether ``path`` exists, following links; errors other than absence raise."""
    return status(path) is not None
