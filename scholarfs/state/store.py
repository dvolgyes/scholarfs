"""The durable library, held under its lock (D9, D22)."""

import contextlib
import copy
import fcntl
import json
import os
import threading
from collections.abc import Callable
from datetime import UTC, datetime
from functools import partial
from pathlib import Path

from loguru import logger

from scholarfs.disk.dump import dump
from scholarfs.disk.exists import exists
from scholarfs.disk.extend import extend
from scholarfs.disk.replace import replace
from scholarfs.stamp import stamp
from scholarfs.state.change import Action, Change
from scholarfs.state.encode import encode
from scholarfs.state.event import Event
from scholarfs.state.library import Library
from scholarfs.state.lock import lock
from scholarfs.state.recover import recover
from scholarfs.state.scan import scan

type Clock = Callable[[], datetime]
type Plan = Callable[[Library], list[Change]]


class Store:
    """The labels, aliases, and history of one library.

    :ivar root: The ``data/`` directory.
    :ivar state: The committed state; replaced whole by each commit.
    :ivar mutex: Serializes transactions.
    :ivar clock: Returns the current time.
    :ivar fd: The descriptor that holds the lock; -1 after ``close``.
    :ivar size: The size of the committed part of ``history.jsonl``.
    :ivar behind: ``library.json`` is older than ``state``.
    """

    root: Path
    state: Library
    mutex: threading.Lock
    clock: Clock
    fd: int
    size: int
    behind: bool

    def __init__(
        self, root: Path, *, clock: Clock = partial(datetime.now, UTC)
    ) -> None:
        """Lock the library and recover its state.

        A second mount stops in ``lock`` with a ``LibraryError`` that names
        the holder, before it changes any file.

        Args:
            root: The ``data/`` directory; created when absent.
            clock: Returns the current time.
        """
        root.mkdir(parents=True, exist_ok=True)
        self.root = root
        self.mutex = threading.Lock()
        self.clock = clock
        self.fd = lock(root)
        with contextlib.ExitStack() as undo:
            undo.callback(self.close)
            self.state = recover(root)
            undo.pop_all()
        self.size = self.log.stat().st_size if exists(self.log) else 0
        self.behind = False

    @property
    def log(self) -> Path:
        """Return the path of ``history.jsonl``."""
        return self.root / "history.jsonl"

    def transact(self, changes: list[Change]) -> list[Event]:
        """Commit ``changes`` as one revision; an empty list commits nothing.

        Args:
            changes: The changes, applied in order.

        Returns:
            The committed events.
        """
        return self.commit(lambda _: changes)

    def commit(self, plan: Plan) -> list[Event]:
        """Commit the changes that ``plan`` returns for the current state.

        The plan runs under the commit lock, so no other commit can change
        the state it reads. The events are written and synced at the
        committed end of the log before ``library.json`` is replaced, so
        recovery can always finish a commit, and a failed write leaves no
        line. Once the events are synced the commit holds: a failed replace
        of ``library.json`` is logged, and the next commit writes the file
        before its events.

        Args:
            plan: Returns the changes for a state, or raises to commit nothing;
                it must not send a request.

        Returns:
            The committed events.
        """
        with self.mutex:
            changes = plan(self.state)
            if not changes:
                return []
            draft = copy.deepcopy(self.state)
            for change in changes:
                draft.apply(change)
            draft.revision += 1
            at = stamp(self.clock())
            first = draft.last_event_id + 1
            events = [
                Event(i, draft.revision, at, c) for i, c in enumerate(changes, first)
            ]
            draft.last_event_id = events[-1].id
            if self.behind:
                replace(self.root / "library.json", dump(encode(self.state)))
                self.behind = False
            self.size = extend(
                self.log,
                self.size,
                [
                    json.dumps(e.row(), ensure_ascii=False).encode() + b"\n"
                    for e in events
                ],
            )
            self.state = draft
            try:
                replace(self.root / "library.json", dump(encode(draft)))
            except OSError as error:
                self.behind = True
                logger.warning(
                    "library.json lags revision {}: {}", draft.revision, error
                )
            return events

    def history(
        self, *, paper: str | None = None, collection: str | None = None
    ) -> list[Event]:
        """Return the committed events about a paper, a collection, or all.

        A collection includes the events under its earlier names.

        Args:
            paper: Keep only the events about this paper.
            collection: Keep only the events about this collection.

        Returns:
            The events, oldest first.
        """
        events = [e for e, _ in scan(self.log)[0]]
        if paper is not None:
            events = [e for e in events if e.change.paper == paper]
        if collection is None:
            return events
        names = {collection}
        for e in reversed(events):
            if e.change.action == Action.RENAME and e.change.new in names:
                names.add(str(e.change.old))
        return [e for e in events if e.change.collection in names]

    def close(self) -> None:
        """Release the lock; a second call does nothing."""
        if self.fd >= 0:
            fcntl.flock(self.fd, fcntl.LOCK_UN)
            os.close(self.fd)
            self.fd = -1
