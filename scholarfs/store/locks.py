"""The locks that serialize the updates of one paper or one saved page."""

import threading


class Locks:  # pylint: disable=too-few-public-methods
    """One lock per key, made at its first use.

    A key is a canonical paper ID, or the mount path of a page of a
    relationship list.

    :ivar mutex: Guards ``held``.
    :ivar held: The lock of each key.
    """

    mutex: threading.Lock
    held: dict[str, threading.Lock]

    def __init__(self) -> None:
        """Create an empty table."""
        self.mutex = threading.Lock()
        self.held = {}

    def __getitem__(self, key: str) -> threading.Lock:
        """Return the lock of ``key``."""
        with self.mutex:
            return self.held.setdefault(key, threading.Lock())
