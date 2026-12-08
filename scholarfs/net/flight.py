"""One execution for concurrent requests of the same thing."""

import threading
from collections.abc import Callable, Hashable
from concurrent.futures import Future
from typing import Any, cast


class Flight:  # pylint: disable=too-few-public-methods
    """Shares one call among the threads that ask for the same key at once.

    :ivar lock: Guards ``running``.
    :ivar running: The pending result of each key in flight.
    """

    lock: threading.Lock
    running: dict[Hashable, Future[Any]]

    def __init__(self) -> None:
        """Create an empty flight table."""
        self.lock = threading.Lock()
        self.running = {}

    def share[T](self, key: Hashable, work: Callable[[], T]) -> T:
        """Return ``work()``, run once for all callers that wait on ``key``.

        Every caller gets the same result, or the same exception.

        Args:
            key: What the call fetches.
            work: The call.

        Returns:
            The result of the call.
        """
        with self.lock:
            future = self.running.get(key)
            leader = future is None
            if future is None:
                future = self.running[key] = Future()
        if leader:
            try:
                future.set_result(work())
            except BaseException as exc:  # noqa: BLE001  # pylint: disable=broad-exception-caught
                future.set_exception(exc)
            finally:
                with self.lock:
                    del self.running[key]
        return cast("T", future.result())
