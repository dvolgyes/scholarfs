import json
import threading
import time
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx2
import pytest

from conftest import Fake
from fs_test import POINT, A, B, C, label, names, slurp
from scholarfs.fs.session import Session
from scholarfs.nodes.assemble import assemble
from scholarfs.jobs.planner import Planner
from scholarfs.recs.publish import publish
from scholarfs.recs.refresh import refresh
from scholarfs.recs.result import Result
from scholarfs.settings.model import Settings
from scholarfs.settings.recs import Recs
from scholarfs.state.store import Store

D = "d" * 40
E = "e" * 40
GONE = "f" * 40
NOW = datetime(2026, 12, 8, 10, 0, tzinfo=UTC)
SIDE = "/collections/retrieval-recommendation.json"
VIEW = "/collections/retrieval-recommendation"


class Advisor:
    """A fake Recommendations API that records each request body."""

    def __init__(self) -> None:
        self.bodies: list[dict[str, Any]] = []
        self.limits: list[str | None] = []
        self.papers = [
            {"paperId": D, "title": "Dee"},
            {"paperId": C},
            {"paperId": A},
            {"paperId": D, "title": "Dee"},
            {"paperId": E, "title": "Eve"},
            {"paperId": B},
            {"paperId": "../x"},
        ]
        self.status = 200
        self.arrived = threading.Event()
        self.release = threading.Event()
        self.release.set()

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        if request.url.path.endswith("/batch"):
            rows = [None if i == GONE else {"paperId": i} for i in body["ids"]]
            return httpx2.Response(200, json=rows)
        self.bodies.append(body)
        self.limits.append(request.url.params.get("limit"))
        self.arrived.set()
        self.release.wait(10)
        if GONE in body["positivePaperIds"]:
            return httpx2.Response(404, json={"error": "Paper not found"})
        return httpx2.Response(self.status, json={"recommendedPapers": self.papers})


@pytest.fixture
def advisor() -> Advisor:
    return Advisor()


@pytest.fixture
def ops(tmp_path: Path, fake: Fake, advisor: Advisor) -> Iterator[Session]:
    store = Store(tmp_path / "data", clock=lambda: NOW)
    settings = Settings(recs=Recs(recommendation_debounce=0.05))
    mount = assemble(store, fake(advisor), settings, point=Path(POINT))
    found = Session(mount, owner=(1000, 1000), mtime=1, invalidate=lambda _: None)
    label(found, A)
    label(found, B, "negative")
    label(found, C, "hidden")
    yield found
    mount.background.refresh.stop()
    mount.pdfs.close()
    store.close()


def side(ops: Session) -> dict[str, Any]:
    found: dict[str, Any] = json.loads(slurp(ops, SIDE)[0])
    return found


def test_a_refresh_sends_the_sample_and_keeps_the_order_without_labelled_papers(
    ops: Session, advisor: Advisor
) -> None:
    assert side(ops)["status"] == "pending"
    refresh(ops.mount, "retrieval")
    assert advisor.bodies == [{"positivePaperIds": [A], "negativePaperIds": [B]}]
    assert advisor.limits == ["100"]
    found = side(ops)
    assert found["ids"] == [D, E]
    assert (found["status"], found["generated_at"]) == ("fresh", "2026-12-08T10:00:00Z")
    sample = ops.mount.store.state.collections["retrieval"].sample_revision
    assert (found["input_revision"], found["dropped"]) == (sample, [])
    assert names(ops, VIEW) == [f"{D} - Dee", f"{E} - Eve"]
    assert b"Dee" in slurp(ops, f"{VIEW}/{D} - Dee/{D}-metadata.json")[0]
    refresh(ops.mount, "retrieval")
    assert len(advisor.bodies) == 1
    assert ops.mount.store.state.collections["retrieval"].papers.get(D) is None


@pytest.mark.parametrize(("value", "kept"), [("positive", False), ("hidden", True)])
def test_a_candidate_labelled_during_a_request_stays_excluded(
    ops: Session, advisor: Advisor, value: str, kept: bool
) -> None:
    advisor.release.clear()
    worker = threading.Thread(target=refresh, args=(ops.mount, "retrieval"))
    worker.start()
    assert advisor.arrived.wait(10)
    label(ops, D, value)
    advisor.release.set()
    worker.join()
    found = side(ops)
    assert found["status"] == ("fresh" if kept else "pending")
    assert found["ids"] == ([E] if kept else [])
    assert all(not name.startswith(D) for name in names(ops, VIEW))
    label(ops, E, "hidden")
    assert side(ops)["ids"] == []


def test_without_positives_the_result_is_empty_and_costs_no_request(
    ops: Session, advisor: Advisor
) -> None:
    ops.mount.store.transact([])
    label(ops, A, "hidden", name="empty")
    refresh(ops.mount, "empty")
    found = json.loads(slurp(ops, "/collections/empty-recommendation.json")[0])
    assert (found["status"], found["ids"]) == ("fresh", [])
    assert advisor.bodies == []


def test_an_unknown_input_is_dropped_from_the_request_and_recorded(
    ops: Session, advisor: Advisor
) -> None:
    label(ops, GONE)
    refresh(ops.mount, "retrieval")
    assert len(advisor.bodies) == 2
    assert advisor.bodies[-1]["positivePaperIds"] == [A]
    assert side(ops)["dropped"] == [GONE]
    assert ops.mount.store.state.label("retrieval", GONE) is not None


def test_a_failure_keeps_the_last_list_and_marks_it_stale(
    ops: Session, advisor: Advisor
) -> None:
    refresh(ops.mount, "retrieval")
    label(ops, E, "negative")
    advisor.status = 400
    advisor.papers = []
    refresh(ops.mount, "retrieval")
    advisor.status = 503
    label(ops, D, "hidden")
    refresh(ops.mount, "retrieval")
    found = side(ops)
    assert found["status"] == "stale"
    assert found["generated_at"] == "2026-12-08T10:00:00Z"
    assert b"retrieval-recommendation" in ops.mount.journal.text()


def test_a_failure_before_any_result_publishes_an_empty_stale_one(
    ops: Session, advisor: Advisor
) -> None:
    advisor.status = 503
    refresh(ops.mount, "retrieval")
    assert (side(ops)["status"], side(ops)["ids"]) == ("stale", [])


@pytest.mark.parametrize(
    ("lag", "generated_at", "status", "woken"),
    [
        (0, "2026-12-08T09:00:00Z", "fresh", False),
        (0, "2026-12-06T09:00:00Z", "fresh", True),
        (1, "2026-12-08T09:00:00Z", "fresh", True),
        (0, "2026-12-08T09:00:00Z", "stale", True),
    ],
)
def test_a_listing_returns_the_published_result_and_plans_a_due_refresh(
    ops: Session,
    advisor: Advisor,
    lag: int,
    generated_at: str,
    status: str,
    woken: bool,
) -> None:
    sample = ops.mount.store.state.collections["retrieval"].sample_revision
    publish(
        ops.mount.layout, "retrieval", Result(sample - lag, generated_at, status, (D,))
    )
    assert names(ops, VIEW) == [f"{D} - Untitled"]
    assert ("retrieval" in ops.mount.background.refresh.due) is woken
    assert side(ops)["status"] == ("stale" if woken else "fresh")
    assert advisor.bodies == []


def test_a_listing_before_the_first_result_is_empty_and_plans_a_refresh(
    ops: Session, advisor: Advisor
) -> None:
    assert names(ops, VIEW) == []
    assert "retrieval" in ops.mount.background.refresh.due
    assert side(ops)["status"] == "pending"
    assert advisor.bodies == []


def test_a_gesture_plans_a_refresh_of_its_collection(ops: Session) -> None:
    ops.mkdir("/collections/fresh", 0o755)
    assert set(ops.mount.background.refresh.due) == {"fresh"}


def test_a_burst_of_changes_costs_one_refresh() -> None:
    calls: list[str] = []
    planner = Planner(0.1, active=True)
    planner.start(calls.append)
    for _ in range(200):
        planner.touch("x")
    planner.touch("y")
    time.sleep(0.4)
    planner.stop()
    assert sorted(calls) == ["x", "y"]
    assert not planner.thread or not planner.thread.is_alive()


def test_a_failed_refresh_does_not_stop_the_planner() -> None:
    calls: list[str] = []

    def work(name: str) -> None:
        calls.append(name)
        if name == "bad":
            raise RuntimeError(name)

    planner = Planner(0.0, active=True)
    planner.start(work)
    planner.wake("bad")
    time.sleep(0.1)
    planner.wake("good")
    time.sleep(0.1)
    planner.stop()
    assert calls == ["bad", "good"]


def test_without_a_key_the_planner_never_runs() -> None:
    planner = Planner(0.0, active=False)
    planner.start(lambda name: pytest.fail(name))
    planner.wake("x")
    planner.stop()
    assert planner.thread is None
    assert planner.due == {"x": planner.due["x"]}


def test_a_session_refreshes_every_collection_at_start_and_stops_at_the_end(
    tmp_path: Path, fake: Fake, advisor: Advisor
) -> None:
    store = Store(tmp_path / "data", clock=lambda: NOW - timedelta(seconds=1))
    mount = assemble(
        store, fake(advisor), Settings(), point=Path(POINT), background=True
    )
    ops = Session(mount, owner=(1000, 1000), mtime=1, invalidate=lambda _: None)
    label(ops, A)
    ops.init_with_config(None, None)
    deadline = time.monotonic() + 10
    while not (mount.layout.recommendations / "retrieval.json").exists():
        assert time.monotonic() < deadline
        time.sleep(0.01)
    ops.destroy("/")
    assert mount.background.refresh.thread is not None
    assert not mount.background.refresh.thread.is_alive()
    assert len(advisor.bodies) == 1
