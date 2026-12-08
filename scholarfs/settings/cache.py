"""Settings of the kept provider answers and paper directories."""

from dataclasses import dataclass

MIB = 1 << 20


@dataclass(frozen=True)
class Cache:
    """How long provider answers and paper directories are kept; times are seconds.

    :ivar s2_cache_ttl: The age limit of a kept S2 answer.
    :ivar pwc_cache_ttl: The age limit of a kept PwC tool result.
    :ivar cache_max_bytes: The size bound of the kept answers on disk.
    :ivar node_cache_ttl: The age limit of a paper directory kept in memory;
        it bounds how late a change of time, or one that the stat
        signatures miss, shows.
    :ivar node_cache_bytes: The size bound of the paper directories kept in
        memory, as an estimate of the bytes they hold.
    """

    s2_cache_ttl: float = 86400.0
    pwc_cache_ttl: float = 3600.0
    cache_max_bytes: int = 1024 * MIB
    node_cache_ttl: float = 10.0
    node_cache_bytes: int = 1024 * MIB
