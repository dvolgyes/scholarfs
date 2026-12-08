"""Settings of the kept provider answers and paper directories."""

from dataclasses import dataclass

MIB = 1 << 20


@dataclass(frozen=True)
class Cache:
    """How long provider answers and paper directories are kept; times are seconds.

    :ivar list_cache_ttl: The age limit of a kept listing: a search, a list,
        a feed, a board and a paper directory in memory. It also bounds how
        late a change of time, or one that the stat signatures miss, shows
        in a paper directory.
    :ivar detail_cache_ttl: The age limit of a kept record of one paper,
        author or catalog entity.
    :ivar cache_max_bytes: The size bound of the kept answers on disk.
    :ivar node_cache_bytes: The size bound of the paper directories kept in
        memory, as an estimate of the bytes they hold.
    """

    list_cache_ttl: float = 1800.0
    detail_cache_ttl: float = 86400.0
    cache_max_bytes: int = 1024 * MIB
    node_cache_bytes: int = 1024 * MIB
