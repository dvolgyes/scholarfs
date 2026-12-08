"""How long a kept provider answer answers."""

from collections.abc import Callable

from scholarfs.settings.cache import Cache


def age(cache: Cache, listing: Callable[[object], bool], parts: object) -> float:
    """Return the age limit of the answer to ``parts``, in seconds.

    A listing changes as the catalog grows, so it is kept for
    ``list_cache_ttl``; a record is kept for ``detail_cache_ttl``.
    """
    return cache.list_cache_ttl if listing(parts) else cache.detail_cache_ttl
