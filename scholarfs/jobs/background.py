"""The background work of one mount."""

from dataclasses import dataclass

from scholarfs.jobs.planner import Planner
from scholarfs.jobs.queue import Queue


@dataclass(frozen=True)
class Background:
    """The two threads that work while the reader does not wait.

    :ivar refresh: Schedules the recommendation refreshes (D20).
    :ivar jobs: Runs the persisted jobs of the positive papers (D19).
    """

    refresh: Planner
    jobs: Queue
