"""The locks that serialize the updates of one paper."""

import threading


class Locks:  # pylint: disable=too-few-public-methods
    """One lock per paper, made at its first use.

    :ivar mutex: Guards ``held``.
    :ivar held: The lock of each paper, by canonical ID.
    """

    mutex: threading.Lock
    held: dict[str, threading.Lock]

    def __init__(self) -> None:
        """Create an empty table."""
        self.mutex = threading.Lock()
        self.held = {}

    def __getitem__(self, key: str) -> threading.Lock:
        """Return the lock of the paper ``key``."""
        with self.mutex:
            return self.held.setdefault(key, threading.Lock())
