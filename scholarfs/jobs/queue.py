"""The background queue that ``data/jobs.json`` persists (D19)."""

import threading
from collections.abc import Callable, Iterable
from datetime import datetime, timedelta
from functools import partial
from pathlib import Path

from loguru import logger

from scholarfs.disk.dump import dump
from scholarfs.disk.replace import replace
from scholarfs.errors import FsError
from scholarfs.jobs.loaded import loaded
from scholarfs.jobs.slot import Slot
from scholarfs.jobs.planner import Planner
from scholarfs.stamp import stamp

ATTEMPTS = 5
BASE = 60.0
CAP = 3600.0


class Queue:
    """Runs the background jobs one at a time and keeps them in ``data/jobs.json``.

    A job is named ``<kind>:<paper id>``. A job that is queued or running is
    not queued again. A failed job runs again after a pause that doubles
    from ``BASE`` up to ``CAP``, at most ``ATTEMPTS`` times in one mount; the
    next mount tries it again. Losing the file loses no decision: the jobs
    are derived again from the files of the positive papers.

    :ivar path: ``data/jobs.json``.
    :ivar planner: Runs each job when it is due; inactive without an API key.
    :ivar clock: Returns the current UTC time.
    :ivar lock: Guards ``slots`` and ``running``.
    :ivar slots: The queued, failed and running jobs.
    :ivar running: The job that runs now.
    """

    path: Path
    planner: Planner
    clock: Callable[[], datetime]
    lock: threading.Lock
    slots: dict[str, Slot]
    running: str | None

    def __init__(
        self, path: Path, planner: Planner, clock: Callable[[], datetime]
    ) -> None:
        """Load the saved jobs and plan each at its next attempt.

        Args:
            path: ``data/jobs.json``.
            planner: Runs each job when it is due.
            clock: Returns the current UTC time.
        """
        self.path = path
        self.planner = planner
        self.clock = clock
        self.lock = threading.Lock()
        self.slots = loaded(path)
        self.running = None
        now = clock()
        for name, slot in self.slots.items():
            due = now if slot.due is None else datetime.fromisoformat(slot.due)
            self.planner.later(name, max(0.0, (due - now).total_seconds()))

    def add(self, names: Iterable[str]) -> None:
        """Queue each job of ``names`` that is not queued or running.

        A job is planned even when the save fails, so that its slot never
        stays without a plan.
        """
        fresh: list[str] = []
        try:
            with self.lock:
                fresh = [n for n in dict.fromkeys(names) if n not in self.slots]
                for name in fresh:
                    self.slots[name] = Slot()
                if fresh:
                    self.save()
        finally:
            for name in fresh:
                self.planner.wake(name)

    def start(self, work: Callable[[str], None]) -> None:
        """Run ``work`` for each due job in the planner thread, when it is active."""
        self.planner.start(partial(self.perform, work))

    def stop(self) -> None:
        """End the thread; the queued jobs stay in the file."""
        self.planner.stop()

    def perform(self, work: Callable[[str], None], name: str) -> None:
        """Run job ``name``; it leaves the queue when it succeeds.

        Args:
            work: Runs one job.
            name: The job.
        """
        with self.lock:
            self.running = name
        try:
            work(name)
        except Exception as exc:  # noqa: BLE001  # pylint: disable=broad-exception-caught
            self.fail(name, exc)
        else:
            with self.lock:
                self.slots.pop(name, None)
                self.save()
        finally:
            with self.lock:
                self.running = None

    def fail(self, name: str, exc: Exception) -> None:
        """Record the failure of job ``name`` and plan its next attempt, if any.

        The attempt is planned even when the save fails.
        """
        if isinstance(exc, FsError):
            reason = exc.message
            logger.warning("the job {} failed: {}", name, reason)
        else:
            reason = repr(exc)
            logger.opt(exception=exc).error("the job {} failed", name)
        delay: float | None = None
        try:
            with self.lock:
                attempts = self.slots.get(name, Slot()).attempts + 1
                delay = (
                    min(CAP, BASE * 2 ** (attempts - 1))
                    if attempts < ATTEMPTS
                    else None
                )
                due = (
                    None
                    if delay is None
                    else stamp(self.clock() + timedelta(seconds=delay))
                )
                self.slots[name] = Slot(attempts, due, reason)
                self.save()
        finally:
            if delay is not None:
                self.planner.later(name, delay)

    def rows(self) -> dict[str, list[dict[str, object]]]:
        """Return the pending, running and failed jobs, as ``jobs.json`` shows them."""
        with self.lock:
            items, running = list(self.slots.items()), self.running
        found: dict[str, list[dict[str, object]]] = {
            "pending": [],
            "running": [],
            "failed": [],
        }
        for name, slot in items:
            group = (
                "running" if name == running else "failed" if slot.reason else "pending"
            )
            found[group].append(slot.row(name))
        return found

    def save(self) -> None:
        """Replace ``data/jobs.json``; the caller holds ``lock``."""
        rows = [slot.row(name) for name, slot in self.slots.items()]
        replace(self.path, dump({"jobs": rows}))
