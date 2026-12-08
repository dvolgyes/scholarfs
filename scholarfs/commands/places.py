"""The checks of the data directory and the mountpoint of a mount."""

from pathlib import Path

import click


def places(data: Path, point: Path) -> tuple[Path, Path]:
    """Return both directories resolved; neither may hold the other.

    The daemon never opens a path through its own mountpoint, so the
    library cannot lie under it, nor the mountpoint inside the library.

    Args:
        data: The ``data/`` directory; created at mount when absent.
        point: The mountpoint.

    Returns:
        The resolved ``data/`` directory and mountpoint.

    Raises:
        click.UsageError: When one directory holds the other.
    """
    data, point = data.resolve(), point.resolve()
    if data.is_relative_to(point) or point.is_relative_to(data):
        raise click.UsageError(f"{point} and {data} must not hold each other")
    return data, point
