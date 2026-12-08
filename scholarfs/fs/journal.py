"""The errors and warnings of one mount session (``log.jsonl``)."""

import errno
import json
import threading
from collections import deque
from collections.abc import Callable
from datetime import UTC, datetime
from functools import partial

from scholarfs.fs.scrub import scrub
from scholarfs.stamp import stamp


class Journal:
    """Keeps the newest log lines in memory, oldest first.

    :ivar lines: The JSON lines.
    :ivar lock: Guards ``lines``.
    :ivar clock: Returns the current time.
    """

    lines: deque[bytes]
    lock: threading.Lock
    clock: Callable[[], datetime]

    def __init__(
        self,
        *,
        size: int = 10_000,
        clock: Callable[[], datetime] = partial(datetime.now, UTC),
    ) -> None:
        """Create an empty journal.

        Args:
            size: The most lines kept; older lines leave first.
            clock: Returns the current time.
        """
        self.lines = deque(maxlen=size)
        self.lock = threading.Lock()
        self.clock = clock

    def add(
        self, path: str, code: int, message: str, *, provider: str | None = None
    ) -> None:
        """Keep one line; URLs in ``path`` and ``message`` lose their secrets.

        Args:
            path: The mount path of the operation.
            code: The errno, or ``0`` for a warning.
            message: What happened.
            provider: The provider involved, if any.
        """
        row = {
            "at": stamp(self.clock()),
            "provider": provider,
            "path": scrub(path),
            "errno": errno.errorcode.get(code),
            "message": scrub(message),
        }
        line = json.dumps(row, ensure_ascii=False).encode() + b"\n"
        with self.lock:
            self.lines.append(line)

    def text(self) -> bytes:
        """Return all kept lines."""
        with self.lock:
            return b"".join(self.lines)
