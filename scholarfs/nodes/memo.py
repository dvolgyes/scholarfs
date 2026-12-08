"""The paper directories kept in memory, bounded by age and size."""

import threading
from collections.abc import Callable, Hashable

from cachetools import TTLCache

from scholarfs.nodes.kept import Kept
from scholarfs.nodes.weight import weight


class Memo:
    """A thread-safe LRU map of kept paper directories.

    An entry older than ``ttl`` is gone; past ``limit`` estimated bytes the
    least recently used entries go. An entry larger than ``limit`` is not
    kept.

    :ivar limit: The size bound in estimated bytes.
    :ivar cache: The entries.
    :ivar lock: Serializes the use of ``cache``.
    """

    limit: int
    cache: TTLCache[Hashable, Kept]
    lock: threading.Lock

    def __init__(self, limit: int, ttl: float, timer: Callable[[], float]) -> None:
        """Keep up to ``limit`` estimated bytes for ``ttl`` seconds of ``timer``.

        Args:
            limit: The size bound in estimated bytes.
            ttl: The age limit in seconds.
            timer: The clock in seconds.
        """
        self.limit = limit
        self.cache = TTLCache(limit, ttl, timer=timer, getsizeof=weight)
        self.lock = threading.Lock()

    def get(self, key: Hashable) -> Kept | None:
        """Return the entry of ``key`` that is not too old; ``None`` without one."""
        with self.lock:
            found: Kept | None = self.cache.get(key)
        return found

    def put(self, key: Hashable, kept: Kept) -> None:
        """Keep ``kept`` under ``key`` when it fits the size bound."""
        if weight(kept) > self.limit:
            return
        with self.lock:
            self.cache[key] = kept

    @property
    def size(self) -> int:
        """The estimated bytes of the kept entries."""
        with self.lock:
            return int(self.cache.currsize)
