"""The background thread that refreshes recommendations (D12, D20)."""

import threading
import time
from collections.abc import Callable

from loguru import logger

GRACE = 10.0


class Planner:
    """Runs the recommendation refresh of each collection in one thread.

    A label change postpones the refresh of its collection by ``debounce``,
    so a bulk import costs one request. A listing of a stale result asks
    for a refresh without delay. Without an API key the background queue
    pauses, so an inactive planner records requests and never runs them.

    :ivar debounce: The quiet time after a change, in seconds.
    :ivar active: Whether the thread may run.
    :ivar cond: Guards ``due`` and wakes the thread.
    :ivar due: The monotonic time at which each collection is refreshed.
    :ivar thread: The running thread, once started.
    """

    debounce: float
    active: bool
    cond: threading.Condition
    due: dict[str, float]
    thread: threading.Thread | None

    def __init__(self, debounce: float, *, active: bool) -> None:
        """Create an idle planner.

        Args:
            debounce: The quiet time after a change, in seconds.
            active: Whether ``start`` runs the thread; ``False`` without an API key.
        """
        self.debounce = debounce
        self.active = active
        self.cond = threading.Condition()
        self.due = {}
        self.thread = None

    def touch(self, name: str) -> None:
        """Refresh collection ``name`` once ``debounce`` passes without another change."""
        with self.cond:
            self.due[name] = time.monotonic() + self.debounce
            self.cond.notify()

    def wake(self, name: str) -> None:
        """Refresh collection ``name`` now, unless a refresh is already planned."""
        with self.cond:
            self.due.setdefault(name, time.monotonic())
            self.cond.notify()

    def start(self, work: Callable[[str], None]) -> None:
        """Run ``work`` for each due collection in a daemon thread, when active."""
        if self.active and self.thread is None:
            self.thread = threading.Thread(
                target=self.run, args=(work,), name="recommendations", daemon=True
            )
            self.thread.start()

    def stop(self) -> None:
        """End the thread; a running refresh has ``GRACE`` seconds to finish."""
        with self.cond:
            self.active = False
            self.cond.notify()
        if self.thread is not None:
            self.thread.join(GRACE)

    def run(self, work: Callable[[str], None]) -> None:
        """Call ``work`` for each collection as it becomes due, until ``stop``.

        A failure is logged, and the thread goes on with the next collection.

        Args:
            work: Refreshes one collection.
        """
        while (name := self.take()) is not None:
            try:
                work(name)
            except Exception:  # noqa: BLE001  # pylint: disable=broad-exception-caught
                logger.exception("the recommendation refresh of {} failed", name)

    def take(self) -> str | None:
        """Wait for the next due collection and return it; ``None`` after ``stop``."""
        with self.cond:
            while self.active:
                if not self.due:
                    self.cond.wait()
                    continue
                name = min(self.due, key=self.due.__getitem__)
                left = self.due[name] - time.monotonic()
                if left <= 0:
                    del self.due[name]
                    return name
                self.cond.wait(left)
            return None
