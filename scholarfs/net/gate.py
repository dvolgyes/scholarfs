"""The scheduler of one provider: spacing, concurrency, and priority (D12)."""

import threading
import time
from collections.abc import Callable, Generator
from contextlib import contextmanager
from errno import EIO

from scholarfs.errors import FsError
from scholarfs.net.budget import Budget


class Gate:
    """Admits the requests of one provider within its budget.

    A request made for a filesystem callback is urgent: no background
    request starts while an urgent one waits.

    :ivar budget: The budget.
    :ivar clock: Returns monotonic seconds.
    :ivar cond: Guards the counters and wakes the waiters.
    :ivar busy: The requests in flight.
    :ivar urgent: The urgent requests that wait.
    :ivar start: The earliest time at which the next request may start.
    """

    budget: Budget
    clock: Callable[[], float]
    cond: threading.Condition
    busy: int
    urgent: int
    start: float

    def __init__(
        self, budget: Budget, *, clock: Callable[[], float] = time.monotonic
    ) -> None:
        """Create an idle gate.

        Args:
            budget: The budget to enforce.
            clock: Returns monotonic seconds.
        """
        self.budget = budget
        self.clock = clock
        self.cond = threading.Condition()
        self.busy = 0
        self.urgent = 0
        self.start = 0.0

    def hold(self, seconds: float) -> None:
        """Start no request for ``seconds``, as a ``Retry-After`` asks."""
        with self.cond:
            self.start = max(self.start, self.clock() + seconds)

    def pause(self, *, urgent: bool) -> float | None:
        """Return how long a request must still wait; ``None`` until woken."""
        if self.busy >= self.budget.slots or (not urgent and self.urgent):
            return None
        return max(0.0, self.start - self.clock())

    def enter(self, *, urgent: bool, deadline: float | None) -> None:
        """Wait for a slot and take it.

        Args:
            urgent: Whether a filesystem callback waits for the request.
            deadline: The monotonic time to give up at; ``None`` waits on.

        Raises:
            FsError: ``EIO`` when the deadline passes first.
        """
        with self.cond:
            self.urgent += urgent
            try:
                while (pause := self.pause(urgent=urgent)) != 0:
                    left = None if deadline is None else deadline - self.clock()
                    if left is not None and left <= 0:
                        raise FsError(EIO, "no request slot before the deadline")
                    self.cond.wait(
                        min((t for t in (pause, left) if t is not None), default=None)
                    )
            finally:
                self.urgent -= urgent
                self.cond.notify_all()
            self.busy += 1
            self.start = max(self.start, self.clock()) + self.budget.interval

    @contextmanager
    def slot(self, *, urgent: bool, deadline: float | None = None) -> Generator[None]:
        """Hold one request slot for the body of a ``with`` statement.

        Args:
            urgent: Whether a filesystem callback waits for the request.
            deadline: The monotonic time to give up at; ``None`` waits on.
        """
        self.enter(urgent=urgent, deadline=deadline)
        try:
            yield
        finally:
            with self.cond:
                self.busy -= 1
                self.cond.notify_all()
