"""The searches of one mount session: run, kept for a while, least recent out."""

import threading
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from errno import EIO
from functools import partial
from typing import Any

from loguru import logger

from scholarfs.errors import FsError
from scholarfs.net.flight import Flight
from scholarfs.search.ages import Ages
from scholarfs.search.query import Query
from scholarfs.search.snapshot import Snapshot

type Key = tuple[str, str]

AGES = Ages()


class Searches:
    """Runs each named search once and keeps its snapshot.

    A completed search, even an empty one, answers until ``ages.done``
    passes; the next access after that runs it again. A failed one fails
    every access at once until ``ages.failed`` passes, then runs again. A
    failed refresh keeps the old hits and runs again after ``ages.failed``. Concurrent runs
    of one search share one request.

    :ivar fetch: Runs one search and returns its hits.
    :ivar size: The most snapshots kept (``max_query_dirs``).
    :ivar ages: When failed and completed searches run again.
    :ivar clock: Returns the current time.
    :ivar flight: Shares concurrent runs.
    :ivar lock: Guards ``kept``.
    :ivar kept: The snapshots, least recently used first.
    """

    fetch: Callable[[Query], list[dict[str, Any]]]
    size: int
    ages: Ages
    clock: Callable[[], datetime]
    flight: Flight
    lock: threading.Lock
    kept: OrderedDict[Key, Snapshot]

    def __init__(
        self,
        fetch: Callable[[Query], list[dict[str, Any]]],
        *,
        size: int = 256,
        ages: Ages = AGES,
        clock: Callable[[], datetime] = partial(datetime.now, UTC),
    ) -> None:
        """Create an empty session.

        Args:
            fetch: Runs one search and returns its hits, or raises
                ``FsError``.
            size: The most snapshots kept.
            ages: When failed and completed searches run again.
            clock: Returns the current time.
        """
        self.fetch = fetch
        self.size = size
        self.ages = ages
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
                ``ages.failed`` ago.
        """
        query = Query.parse(root, name)
        key = (root, name)
        with self.lock:
            snap = self.kept.get(key)
            if snap is not None:
                self.kept.move_to_end(key)
        if snap is None or self.stale(snap):
            snap = self.flight.share(key, partial(self.execute, query))
        if snap.error is not None:
            raise FsError(snap.code or EIO, snap.error)
        return snap

    def stale(self, snap: Snapshot) -> bool:
        """Return whether ``snap`` runs again at its next access.

        A failure runs again after ``ages.failed``; hits run again after
        ``ages.done``, but not within ``ages.failed`` of a failed refresh.
        """
        now = self.clock()
        if snap.at is None:
            return True
        if snap.error is not None:
            return (now - snap.at).total_seconds() >= self.ages.failed
        if snap.failed and (now - snap.failed).total_seconds() < self.ages.failed:
            return False
        return (now - snap.at).total_seconds() >= self.ages.done

    def execute(self, query: Query) -> Snapshot:
        """Run ``query`` and keep its snapshot; a failed refresh keeps the old hits.

        A caller that found no fresh snapshot can share a run only after
        another run ended, so the kept snapshot is checked again first.
        """
        key = (query.root, query.name)
        with self.lock:
            old = self.kept.get(key)
        if old is not None and not self.stale(old):
            return old
        at = self.clock()
        try:
            snap = Snapshot(query, at, tuple(self.fetch(query)))
        except FsError as exc:
            logger.warning("{}/{}: {}", query.root, query.name, exc.message)
            snap = Snapshot(query, at, error=exc.message, code=exc.code)
        with self.lock:
            old = self.kept.get(key)
            if snap.error is not None and old is not None and old.error is None:
                snap = replace(old, failed=at)
            self.kept[key] = snap
            self.kept.move_to_end(key)
            while len(self.kept) > self.size:
                self.kept.popitem(last=False)
        return snap
