"""The recent failures of PDF downloads."""

import threading
import time
from collections.abc import Callable

from scholarfs.errors import FsError


class Failures:
    """Answers a failed download again, without a request, until ``ttl`` passes.

    :ivar ttl: How long a failure answers, in seconds.
    :ivar clock: Returns monotonic seconds.
    :ivar lock: Guards ``recent``.
    :ivar recent: The expiry time, errno and reason of each failed key.
    """

    ttl: float
    clock: Callable[[], float]
    lock: threading.Lock
    recent: dict[str, tuple[float, int, str]]

    def __init__(
        self, ttl: float, *, clock: Callable[[], float] = time.monotonic
    ) -> None:
        """Create an empty table.

        Args:
            ttl: How long a failure answers, in seconds.
            clock: Returns monotonic seconds.
        """
        self.ttl = ttl
        self.clock = clock
        self.lock = threading.Lock()
        self.recent = {}

    def add(self, key: str, error: FsError) -> None:
        """Record the failure of ``key``."""
        with self.lock:
            self.recent[key] = (self.clock() + self.ttl, error.code, error.message)

    def check(self, key: str) -> tuple[int, str] | None:
        """Return the errno and reason of the recent failure of ``key``, if any."""
        with self.lock:
            found = self.recent.get(key)
            if found is None:
                return None
            until, code, message = found
            if self.clock() >= until:
                del self.recent[key]
                return None
            return code, f"{message} (retried after failure_ttl)"
