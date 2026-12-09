"""Provider answers kept on disk for a fixed time."""

import hashlib
import json
import time
from collections.abc import Callable
from typing import Any

from scholarfs.net.opener import Opener


class Shelf:
    """Keeps JSON objects under the digest of the request that gave them.

    An entry holds its value and the time it was kept, as JSON: it never
    holds a header or an unpickled object. An entry older than ``age`` gives
    for its request, or one that does not parse, is a miss and is removed.

    :ivar disk: Gives the store of entries; shelves may share one.
    :ivar age: The seconds that the entry of a request answers.
    :ivar clock: Returns the current time, in seconds since the epoch.
    """

    disk: Opener
    age: Callable[[object], float]
    clock: Callable[[], float]

    def __init__(
        self,
        disk: Opener,
        age: Callable[[object], float],
        *,
        clock: Callable[[], float] = time.time,
    ) -> None:
        """Bind a store and the age limits of its entries.

        Args:
            disk: Gives the store of entries.
            age: The seconds that the entry of a request answers.
            clock: Returns the current time, in seconds since the epoch.
        """
        self.disk = disk
        self.age = age
        self.clock = clock

    @staticmethod
    def name(parts: object) -> str:
        """Return the key of the request that ``parts`` describe, as JSON."""
        text = json.dumps(parts, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(text.encode()).hexdigest()

    def get(self, parts: object) -> dict[str, Any] | None:
        """Return the value kept for ``parts``; ``None`` when it is missing or old."""
        key = self.name(parts)
        raw = self.disk().get(key)
        if raw is None:
            return None
        try:
            found = json.loads(raw)
        except ValueError:
            found = None
        match found:
            case {"at": int() | float() as at, "value": dict() as value} if (
                0 <= self.clock() - at < self.age(parts)
            ):
                return value
        self.disk().delete(key)
        return None

    def put(self, parts: object, value: dict[str, Any]) -> None:
        """Keep ``value`` as the answer for ``parts``."""
        entry = {"at": self.clock(), "value": value}
        self.disk().set(self.name(parts), json.dumps(entry).encode())
