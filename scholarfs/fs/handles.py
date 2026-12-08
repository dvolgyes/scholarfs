"""Open file handles."""

import itertools
import threading
from collections.abc import Iterator


class Handles[T]:
    """A thread-safe table of open handles; numbers start at 1.

    :ivar lock: Guards ``open``.
    :ivar open: Handle number to its state.
    :ivar fresh: Gives new handle numbers.
    """

    lock: threading.Lock
    open: dict[int, T]
    fresh: Iterator[int]

    def __init__(self) -> None:
        """Create an empty table."""
        self.lock = threading.Lock()
        self.open = {}
        self.fresh = itertools.count(1)

    def add(self, state: T) -> int:
        """Store ``state`` and return its new handle number."""
        with self.lock:
            fh = next(self.fresh)
            self.open[fh] = state
        return fh

    def get(self, fh: int) -> T | None:
        """Return the state of ``fh``, or ``None`` when it is not open."""
        with self.lock:
            return self.open.get(fh)

    def drop(self, fh: int) -> T | None:
        """Close ``fh`` and return its state; ``None`` when it is not open."""
        with self.lock:
            return self.open.pop(fh, None)
