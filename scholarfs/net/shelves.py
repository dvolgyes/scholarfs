"""The shelves of kept S2 and PwC answers of one library."""

from functools import partial
from pathlib import Path

from diskcache_rs._diskcache_rs import PyCache

from scholarfs.net.age import age
from scholarfs.net.shelf import Shelf
from scholarfs.pwc import listing as pwc
from scholarfs.s2 import listing as s2
from scholarfs.settings.cache import Cache


def shelves(root: Path, cache: Cache) -> tuple[Shelf, Shelf]:
    """Return the S2 and PwC shelves over one store in ``<root>/cache/http``.

    Args:
        root: The ``data/`` directory.
        cache: The age limits of listings and records, and the size bound.

    Returns:
        The S2 shelf and the PwC shelf.
    """
    disk = PyCache(str(root / "cache" / "http"), max_size=cache.cache_max_bytes)
    return (
        Shelf(disk, partial(age, cache, s2.listing)),
        Shelf(disk, partial(age, cache, pwc.listing)),
    )
