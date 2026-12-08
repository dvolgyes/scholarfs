"""A leaderboard generation that never replaces a complete one with less."""

from collections.abc import Callable
from datetime import datetime
from errno import EIO
from pathlib import Path
from typing import Any

from scholarfs.errors import FsError
from scholarfs.pwc.bench import bench
from scholarfs.pwc.client import Client
from scholarfs.pwc.saved import saved


def benched(
    client: Client, key: str, path: Path, *, clock: Callable[[], datetime]
) -> dict[str, Any]:
    """Return a new generation of dataset ``key``.

    Args:
        client: The MCP client.
        key: The dataset catalog ID.
        path: The cache file, whose complete generation a partial one must not replace.
        clock: The current time.

    Returns:
        The generation.

    Raises:
        FsError: ``EIO`` when the new generation is partial and the saved one complete,
            so the saved one stays, marked stale.
    """
    found = bench(client, key, clock=clock)
    old = saved(path)
    if (
        found["coverage"] == "partial"
        and old
        and old.data.get("coverage") == "complete"
    ):
        raise FsError(EIO, f"get_benchmark {key}: partial refresh: {found['reasons']}")
    return found
