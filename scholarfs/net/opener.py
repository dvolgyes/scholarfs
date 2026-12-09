"""A disk cache that opens on first use."""

import threading
from pathlib import Path

from diskcache_rs._diskcache_rs import PyCache


class Opener:  # pylint: disable=too-few-public-methods
    """Opens its cache at the first call, then gives the same cache.

    An open ``PyCache`` runs a thread. A mount that detaches forks after it
    is built, and the forked daemon has no copy of that thread: when the
    daemon frees a cache opened before the fork, it waits for the thread
    forever. The first call comes from a kernel request, in the daemon.

    :ivar path: The directory of the cache.
    :ivar size: The size bound in bytes; ``None`` keeps the default.
    :ivar cache: The open cache; ``None`` before the first call.
    :ivar lock: Serializes the opening.
    """

    path: Path
    size: int | None
    cache: PyCache | None
    lock: threading.Lock

    def __init__(self, path: Path, *, size: int | None = None) -> None:
        """Bind the directory and the size bound; open nothing.

        Args:
            path: The directory of the cache.
            size: The size bound in bytes; ``None`` keeps the default.
        """
        self.path = path
        self.size = size
        self.cache = None
        self.lock = threading.Lock()

    def __call__(self) -> PyCache:
        """Return the cache; open it if this is the first call."""
        with self.lock:
            if self.cache is None:
                self.cache = PyCache(str(self.path), max_size=self.size)
            return self.cache
