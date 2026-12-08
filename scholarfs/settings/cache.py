"""Settings of the kept provider answers."""

from dataclasses import dataclass

MIB = 1 << 20


@dataclass(frozen=True)
class Cache:
    """How long provider answers are kept and answer again; times are seconds.

    :ivar s2_cache_ttl: The age limit of a kept S2 answer.
    :ivar pwc_cache_ttl: The age limit of a kept PwC tool result.
    :ivar cache_max_bytes: The size bound of the kept answers on disk.
    """

    s2_cache_ttl: float = 86400.0
    pwc_cache_ttl: float = 3600.0
    cache_max_bytes: int = 1024 * MIB
