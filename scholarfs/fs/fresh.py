"""Names just created by ``symlink``, which read as links for a while."""

import threading
import time
from collections.abc import Callable


class Fresh:
    """The link targets of new names, each kept for ``ttl`` seconds.

    The kernel checks that the name a ``symlink`` creates is a link. The
    name then shows the entry directory once the kernel looks again,
    after its entry timeout.

    :ivar ttl: How long a name reads as a link.
    :ivar clock: Returns monotonic seconds.
    :ivar lock: Guards ``links``.
    :ivar links: The target and expiry of each new name.
    """

    ttl: float
    clock: Callable[[], float]
    lock: threading.Lock
    links: dict[str, tuple[str, float]]

    def __init__(
        self, ttl: float, *, clock: Callable[[], float] = time.monotonic
    ) -> None:
        """Start with no names.

        Args:
            ttl: How long a name reads as a link.
            clock: Returns monotonic seconds.
        """
        self.ttl = ttl
        self.clock = clock
        self.lock = threading.Lock()
        self.links = {}

    def add(self, path: str, target: str) -> None:
        """Make ``path`` read as a link to ``target``; forget expired names."""
        now = self.clock()
        with self.lock:
            self.links = {p: row for p, row in self.links.items() if row[1] > now}
            self.links[path] = (target, now + self.ttl)

    def get(self, path: str) -> str | None:
        """Return the target of ``path`` while it is fresh."""
        with self.lock:
            row = self.links.get(path)
        return row[0] if row and row[1] > self.clock() else None
