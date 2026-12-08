from datetime import UTC, datetime
from errno import EIO
from pathlib import Path

import pytest

from conftest import once
from scholarfs.disk.replace import replace
from scholarfs.errors import FsError
from scholarfs.jobs.planner import Planner
from scholarfs.jobs.queue import Queue


def clock() -> datetime:
    return datetime(2026, 12, 8, tzinfo=UTC)


@pytest.fixture
def queue(tmp_path: Path) -> Queue:
    return Queue(tmp_path / "jobs.json", Planner(0, active=False), clock)


def test_a_failed_save_in_add_still_plans_the_job(
    queue: Queue, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("scholarfs.jobs.queue.replace", once(replace))
    with pytest.raises(OSError, match="injected"):
        queue.add(["meta:x"])
    assert set(queue.planner.due) == {"meta:x"}
    queue.add(["meta:x"])
    assert set(queue.slots) == {"meta:x"}


def test_a_failed_save_in_fail_still_plans_the_retry(
    queue: Queue, monkeypatch: pytest.MonkeyPatch
) -> None:
    queue.add(["meta:x"])
    queue.planner.due.clear()
    monkeypatch.setattr("scholarfs.jobs.queue.replace", once(replace))
    with pytest.raises(OSError, match="injected"):
        queue.fail("meta:x", FsError(EIO, "down"))
    assert set(queue.planner.due) == {"meta:x"}
    assert queue.slots["meta:x"].attempts == 1
