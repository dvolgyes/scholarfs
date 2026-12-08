"""The searches of one mount session: run once, kept, least recent out."""

import threading
from collections import OrderedDict
from collections.abc import Callable
from datetime import UTC, datetime
from errno import EIO
from functools import partial
from typing import Any

from loguru import logger

from scholarfs.errors import FsError
from scholarfs.net.flight import Flight
from scholarfs.search.query import Query
from scholarfs.search.snapshot import Snapshot

type Key = tuple[str, str]


class Searches:
    """Runs each named search once and keeps its snapshot.

    A completed search, even an empty one, never runs again while kept. A
    failed one fails every access at once until ``ttl`` passes, then runs
    again. Concurrent first accesses share one run.

    :ivar fetch: Runs one search and returns its hits.
    :ivar size: The most snapshots kept (``max_query_dirs``).
    :ivar ttl: Seconds before a failed search runs again (``failure_ttl``).
    :ivar clock: Returns the current time.
    :ivar flight: Shares concurrent runs.
    :ivar lock: Guards ``kept``.
    :ivar kept: The snapshots, least recently used first.
    """

    fetch: Callable[[Query], list[dict[str, Any]]]
    size: int
    ttl: float
    clock: Callable[[], datetime]
    flight: Flight
    lock: threading.Lock
    kept: OrderedDict[Key, Snapshot]

    def __init__(
        self,
        fetch: Callable[[Query], list[dict[str, Any]]],
        *,
        size: int = 256,
        ttl: float = 60.0,
        clock: Callable[[], datetime] = partial(datetime.now, UTC),
    ) -> None:
        """Create an empty session.

        Args:
            fetch: Runs one search and returns its hits, or raises
                ``FsError``.
            size: The most snapshots kept.
            ttl: Seconds before a failed search runs again.
            clock: Returns the current time.
        """
        self.fetch = fetch
        self.size = size
        self.ttl = ttl
        self.clock = clock
        self.flight = Flight()
        self.lock = threading.Lock()
        self.kept = OrderedDict()

    def peek(self, root: str, name: str) -> Snapshot:
        """Return the kept snapshot, or a pending one, without a request.

        Args:
            root: The search root.
            name: The directory name; one that is not a search gives
                ``ENOENT``.

        Returns:
            The snapshot.
        """
        query = Query.parse(root, name)
        with self.lock:
            return self.kept.get((root, name)) or Snapshot(query)

    def names(self, root: str) -> list[str]:
        """Return the names of the kept searches under ``root``."""
        with self.lock:
            return [name for top, name in self.kept if top == root]

    def get(self, root: str, name: str) -> Snapshot:
        """Return the completed snapshot, running the search when needed.

        Args:
            root: The search root.
            name: The directory name.

        Returns:
            A snapshot in state ``ok`` or ``partial``.

        Raises:
            FsError: ``ENOENT`` for a name that is not a search; the errno
                of the failure when the search fails or failed less than
                ``ttl`` ago.
        """
        query = Query.parse(root, name)
        key = (root, name)
        with self.lock:
            snap = self.kept.get(key)
            if snap is not None:
                self.kept.move_to_end(key)
        if snap is None or (snap.error is not None and self.stale(snap)):
            snap = self.flight.share(key, partial(self.execute, query))
        if snap.error is not None:
            raise FsError(snap.code or EIO, snap.error)
        return snap

    def stale(self, snap: Snapshot) -> bool:
        """Return whether a failed snapshot is older than ``ttl``."""
        return snap.at is None or (self.clock() - snap.at).total_seconds() >= self.ttl

    def execute(self, query: Query) -> Snapshot:
        """Run ``query`` and keep its snapshot, success or failure."""
        at = self.clock()
        try:
            snap = Snapshot(query, at, tuple(self.fetch(query)))
        except FsError as exc:
            logger.warning("{}/{}: {}", query.root, query.name, exc.message)
            snap = Snapshot(query, at, error=exc.message, code=exc.code)
        with self.lock:
            self.kept[query.root, query.name] = snap
            self.kept.move_to_end((query.root, query.name))
            while len(self.kept) > self.size:
                self.kept.popitem(last=False)
        return snap
