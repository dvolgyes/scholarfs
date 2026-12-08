"""The shelves of kept S2 and PwC answers of one library."""

from pathlib import Path

from diskcache_rs._diskcache_rs import PyCache

from scholarfs.net.shelf import Shelf
from scholarfs.settings.cache import Cache


def shelves(root: Path, cache: Cache) -> tuple[Shelf, Shelf]:
    """Return the S2 and PwC shelves over one store in ``<root>/cache/http``.

    Args:
        root: The ``data/`` directory.
        cache: The age limits and the size bound.

    Returns:
        The S2 shelf and the PwC shelf.
    """
    disk = PyCache(str(root / "cache" / "http"), max_size=cache.cache_max_bytes)
    return Shelf(disk, cache.s2_cache_ttl), Shelf(disk, cache.pwc_cache_ttl)
