import hashlib
import json
import os
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from typing import Any

import httpx2
import pytest

from conftest import Fake
from documents_test import save
from fs_test import POINT, A, B, label, names, slurp
from scholarfs.fs.session import Session
from scholarfs.jobs.execute import execute
from scholarfs.jobs.planner import Planner
from scholarfs.jobs.queue import ATTEMPTS, Queue
from scholarfs.jobs.transcribe import RENDERER
from scholarfs.jobs.wanted import wanted
from scholarfs.net.api import Api
from scholarfs.net.budget import Budget
from scholarfs.net.gate import Gate
from scholarfs.nodes.assemble import assemble
from scholarfs.nodes.mount import Mount
from scholarfs.s2.connect import BASE
from scholarfs.settings.model import Settings
from scholarfs.state.store import Store

NEW = "9" * 40
BODY = "Introduction\n\nWe study *things*."
TEXT = {
    "paperId": A,
    "text": BODY,
    "disclaimer": "Text extracted under CC BY 4.0.",
    "pdfHash": "f" * 40,
    "parser": "grobid",
    "pageCount": 3,
}
NOW = datetime(2026, 12, 8, 10, 0, tzinfo=UTC)
JOBS = "/.paperfs/jobs.json"


class Records:
    """A fake batch endpoint that answers with full records and logs each body."""

    def __init__(self) -> None:
        self.asked: list[list[str]] = []
        self.status = 200
        self.renamed: dict[str, str] = {}
        self.missing: set[str] = set()
        self.documents: dict[str, dict[str, Any]] = {}
        self.extra: dict[str, Any] = {}
        self.texts: list[str] = []
        self.text_status = 200

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        path = request.url.path
        if path.endswith("/full-document"):
            key = path.split("/")[-2]
            self.texts.append(key)
            if self.text_status != 200:
                return httpx2.Response(self.text_status, json={"error": "down"})
            if key not in self.documents:
                return httpx2.Response(404, json={"error": "no text"})
            return httpx2.Response(200, json=self.documents[key])
        if path.endswith("/references"):
            return httpx2.Response(200, json={"offset": 0, "data": []})
        if not path.endswith("/batch"):
            return httpx2.Response(200, json={"recommendedPapers": []})
        ids = json.loads(request.content)["ids"]
        self.asked.append(ids)
        if self.status != 200:
            return httpx2.Response(self.status, json={"error": "down"})
        rows = [
            None
            if i in self.missing
            else {
                "paperId": self.renamed.get(i, i),
                "title": f"Paper {i[:4]}",
                "abstract": "We study things.",
                "authors": [{"authorId": "1", "name": "Ada Lovelace"}],
                "year": 2024,
            }
            | self.extra
            for i in ids
        ]
        return httpx2.Response(200, json=rows)


@pytest.fixture
def records() -> Records:
    return Records()


def build(tmp_path: Path, api: Api, *, background: bool) -> Session:
    store = Store(tmp_path / "data", clock=lambda: NOW)
    mount = assemble(store, api, Settings(), point=Path(POINT), background=background)
    return Session(mount, owner=(1000, 1000), mtime=1, invalidate=lambda _: None)


@pytest.fixture
def ops(tmp_path: Path, fake: Fake, records: Records) -> Iterator[Session]:
    found = build(tmp_path, fake(records), background=False)
    yield found
    found.mount.background.jobs.stop()
    found.mount.pdfs.close()
    found.mount.store.close()


def shown(ops: Session) -> dict[str, list[dict[str, Any]]]:
    found: dict[str, list[dict[str, Any]]] = json.loads(slurp(ops, JOBS)[0])
    return found


def assets(ops: Session, key: str) -> dict[str, dict[str, Any]]:
    index = ops.mount.layout.file(key, "-manifest.json")
    found: dict[str, dict[str, Any]] = json.loads(index.read_bytes())["assets"]
    return found


def outcome(ops: Session, key: str, name: str = "-metadata.json") -> tuple[str, str]:
    found = assets(ops, key)[f"{key}{name}"]
    return found["state"], found["reason"]


def pending(ops: Session) -> list[str]:
    return [f"{r['job']}:{r['paper_id']}" for r in shown(ops)["pending"]]


def drain(mount: Mount) -> None:
    for name in list(mount.background.jobs.slots):
        mount.background.jobs.perform(partial(execute, mount), name)


def test_a_positive_gesture_queues_the_metadata_of_the_paper(
    ops: Session, records: Records
) -> None:
    ops.mount.resolver.find(A)
    ops.mount.resolver.find(B)
    records.asked.clear()
    ops.mkdir("/collections/retrieval", 0o755)
    ops.mkdir(f"/collections/retrieval-negative-sample/{B}", 0o755)
    assert shown(ops)["pending"] == []
    ops.mkdir(f"/collections/retrieval/{A}", 0o755)
    assert pending(ops) == [f"detail:{A}", f"fulltext:{A}", f"references:{A}"]
    saved = json.loads((ops.mount.layout.jobs).read_bytes())
    assert [r["paper_id"] for r in saved["jobs"]] == [A, A, A]
    assert records.asked == []


def test_the_metadata_job_saves_the_snapshots_once(
    ops: Session, records: Records
) -> None:
    label(ops, A)
    ops.mount.background.jobs.add([f"detail:{A}"])
    drain(ops.mount)
    layout = ops.mount.layout
    assert records.asked == [[A]]
    assert (
        json.loads(layout.file(A, "-metadata.json").read_bytes())["title"]
        == "Paper aaaa"
    )
    assert b"We study things." in layout.file(A, "-abstract.md").read_bytes()
    assert b"Lovelace" in layout.file(A, ".bib").read_bytes()
    names = {f"{A}-metadata.json", f"{A}-abstract.md", f"{A}.bib", f"{A}.pdf"}
    assert set(assets(ops, A)) == names
    assert outcome(ops, A, ".pdf")[0] == "unavailable"
    assert shown(ops) == {"pending": [], "running": [], "failed": []}
    assert json.loads(layout.jobs.read_bytes()) == {"jobs": []}
    ops.mkdir("/collections/other", 0o755)
    ops.mkdir(f"/collections/other/{A}", 0o755)
    assert pending(ops) == [f"fulltext:{A}", f"references:{A}"]


def test_a_failed_job_waits_longer_each_time_and_stops_after_its_attempts(
    ops: Session, records: Records
) -> None:
    records.status = 503
    ops.mount.background.jobs.add([f"detail:{A}"])
    due: list[str | None] = []
    for _ in range(ATTEMPTS):
        drain(ops.mount)
        due.append(ops.mount.background.jobs.slots[f"detail:{A}"].due)
    assert due[:3] == [
        "2026-12-08T10:01:00Z",
        "2026-12-08T10:02:00Z",
        "2026-12-08T10:04:00Z",
    ]
    assert due[-1] is None
    (row,) = shown(ops)["failed"]
    assert (row["attempts"], row["next_attempt"]) == (ATTEMPTS, None)
    assert row["reason"].endswith("no answer after retries")
    assert not ops.mount.layout.file(A, "-metadata.json").exists()
    assert outcome(ops, A) == ("failed", row["reason"])


def test_a_bad_record_or_an_unknown_kind_fails_with_its_reason(
    ops: Session, records: Records
) -> None:
    records.renamed[A] = "../x"
    ops.mount.background.jobs.add([f"detail:{A}", f"summary:{B}"])
    drain(ops.mount)
    reasons = {r["paper_id"]: r["reason"] for r in shown(ops)["failed"]}
    assert reasons == {
        A: "the S2 record has no valid paperId",
        B: "ValueError(\"no job of kind 'summary'\")",
    }
    assert not ops.mount.layout.file(A, "-metadata.json").exists()
    assert outcome(ops, A) == ("failed", reasons[A])


def test_the_saved_queue_survives_a_restart_and_a_damaged_one_is_dropped(
    tmp_path: Path,
) -> None:
    path = tmp_path / "jobs.json"

    def clock() -> datetime:
        return NOW

    first = Queue(path, Planner(0.0, active=False), clock)
    first.add([f"detail:{A}", f"detail:{B}", f"detail:{A}"])
    first.fail(f"detail:{B}", RuntimeError("boom"))
    again = Queue(path, Planner(0.0, active=False), clock)
    assert list(again.slots) == [f"detail:{A}", f"detail:{B}"]
    assert again.slots[f"detail:{B}"].attempts == 0
    assert again.slots[f"detail:{B}"].reason == "RuntimeError('boom')"
    assert again.planner.due[f"detail:{B}"] - time.monotonic() == pytest.approx(
        60, abs=1
    )
    good = {"job": "detail", "paper_id": A, "next_attempt": None, "reason": None}
    damaged = [
        {"jobs": [good | {"paper_id": "../x"}]},
        {"jobs": [good | {"paper_id": 5}]},
        {"jobs": [good | {"job": "x"}]},
        {"jobs": [good | {"next_attempt": "2026-12-08T10:00:00"}]},
        {"jobs": [good | {"next_attempt": "soon"}]},
        {"jobs": [good | {"reason": 5}]},
        {"jobs": [{"job": "detail"}]},
        {"jobs": 5},
    ]
    for text in ["{", *map(json.dumps, damaged)]:
        path.write_text(text)
        assert Queue(path, Planner(0.0, active=False), clock).slots == {}


def test_a_record_under_another_id_retires_the_old_one(
    ops: Session, records: Records
) -> None:
    label(ops, A)
    records.renamed[A] = NEW
    ops.mount.background.jobs.add([f"detail:{A}"])
    drain(ops.mount)
    state = ops.mount.store.state
    assert state.canonical(A) == NEW
    assert state.label("retrieval", NEW) is not None
    assert list(ops.mount.background.jobs.slots) == [
        f"detail:{NEW}",
        f"fulltext:{NEW}",
        f"references:{NEW}",
    ]
    assert not ops.mount.layout.file(A, "-metadata.json").exists()
    assert "retrieval" in ops.mount.background.refresh.due


def test_an_unknown_paper_finishes_without_files(
    ops: Session, records: Records
) -> None:
    records.missing.add(A)
    ops.mount.background.jobs.add([f"detail:{A}"])
    drain(ops.mount)
    assert ops.mount.background.jobs.slots == {}
    assert not ops.mount.layout.file(A, "-metadata.json").exists()
    assert outcome(ops, A)[0] == "unavailable"
    label(ops, A)
    ops.mkdir("/collections/other", 0o755)
    ops.mkdir(f"/collections/other/{A}", 0o755)
    assert list(ops.mount.background.jobs.slots) == [f"fulltext:{A}", f"references:{A}"]


def test_a_session_derives_the_jobs_and_runs_them_only_with_a_key(
    tmp_path: Path, fake: Fake, records: Records
) -> None:
    for background, ran in ((False, []), (True, [[A]])):
        ops = build(tmp_path / str(background), fake(records), background=background)
        label(ops, A)
        label(ops, B, "negative")
        records.asked.clear()
        ops.init_with_config(None, None)
        deadline = time.monotonic() + 10
        while background and ops.mount.background.jobs.slots:
            assert time.monotonic() < deadline
            time.sleep(0.01)
        assert records.asked == ran
        assert records.texts == [A for _ in ran]
        assert [r["paper_id"] for r in shown(ops)["pending"]] == (
            [] if background else [A, A, A]
        )
        ops.destroy("/")


def test_a_filesystem_lookup_goes_before_queued_jobs(tmp_path: Path) -> None:
    order: list[str] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        ids = json.loads(request.content)["ids"]
        order.append(ids[0])
        rows = [{"paperId": i.removeprefix("DOI:").ljust(40, "0")} for i in ids]
        return httpx2.Response(200, json=rows)

    gate = Gate(Budget(interval=0.0, slots=1))
    api = Api(BASE, httpx2.Client(transport=httpx2.MockTransport(answer)), gate)
    ops = build(tmp_path, api, background=True)
    ops.mount.background.jobs.add(f"detail:{i:040x}" for i in range(1, 501))
    gate.hold(0.3)
    ops.mount.background.jobs.start(partial(execute, ops.mount))
    time.sleep(0.1)
    assert (order, gate.urgent) == ([], 0)
    ops.mount.resolver.find("DOI:abc")
    ops.mount.background.jobs.stop()
    assert order[0] == "DOI:abc"
    assert len(order) > 1
    ops.mount.pdfs.close()
    ops.mount.store.close()


def test_extracted_text_without_a_pdf_url_gives_markdown_and_no_pdf(
    ops: Session, records: Records
) -> None:
    records.documents[A] = TEXT
    ops.mount.resolver.find(A)
    ops.mkdir("/collections/retrieval", 0o755)
    ops.mkdir(f"/collections/retrieval/{A}", 0o755)
    drain(ops.mount)
    home = f"/papers/{A}"
    listed = names(ops, home)
    assert {f"{A}-content.md", "source"} <= set(listed)
    assert f"{A}.pdf" not in listed
    assert slurp(ops, f"{home}/{A}-content.md")[0] == BODY.encode() + b"\n"
    saved = slurp(ops, f"{home}/source/{A}-full-document.json")[0]
    assert json.loads(saved) == TEXT
    found = assets(ops, A)
    content = found[f"{A}-content.md"]
    assert (content["origin"], content["renderer"]) == ("semantic-scholar", RENDERER)
    assert content["input_sha256"] == hashlib.sha256(saved).hexdigest()
    assert content["license"] == found[f"source/{A}-full-document.json"]["license"]
    assert content["license"] == TEXT["disclaimer"]
    assert outcome(ops, A, ".pdf")[0] == "unavailable"
    assert ops.mount.background.jobs.slots == {}
    assert wanted(ops.mount.layout, A) == []


@pytest.mark.parametrize(("status", "state"), [(404, "unavailable"), (503, "failed")])
def test_missing_text_is_unavailable_and_a_failure_is_tried_again(
    ops: Session, records: Records, status: int, state: str
) -> None:
    if status != 404:
        records.text_status = status
    ops.mount.background.jobs.add([f"fulltext:{A}"])
    drain(ops.mount)
    assert assets(ops, A)[f"source/{A}-full-document.json"]["state"] == state
    assert not ops.mount.layout.file(A, "-content.md").exists()
    again = [f"fulltext:{A}"] if state == "failed" else []
    assert wanted(ops.mount.layout, A) == [f"detail:{A}", *again, f"references:{A}"]


def test_the_reader_markdown_stays_selected_and_the_response_is_kept(
    ops: Session, records: Records
) -> None:
    records.documents[A] = TEXT
    ops.mount.resolver.find(A)
    (ops.mount.layout.papers / A).mkdir(parents=True)
    save(ops, f"/papers/{A}/{A}-content.md", b"# My notes\n")
    final = ops.mount.layout.file(A, "-content.md")
    ops.mount.background.jobs.add([f"fulltext:{A}"])
    drain(ops.mount)
    assert final.read_bytes() == b"# My notes\n"
    assert assets(ops, A)[final.name]["origin"] == "user"
    assert json.loads(ops.mount.layout.document(A).read_bytes()) == TEXT


@pytest.mark.parametrize(
    "change", [{"text": None}, {"text": " \n"}, {"disclaimer": 7}], ids=str
)
def test_a_response_without_text_fails_and_writes_nothing(
    ops: Session, records: Records, change: dict[str, Any]
) -> None:
    records.documents[A] = TEXT | change
    ops.mount.background.jobs.add([f"fulltext:{A}"])
    drain(ops.mount)
    (row,) = shown(ops)["failed"]
    assert (row["attempts"], row["reason"]) == (
        1,
        "the full-document response has no text",
    )
    assert assets(ops, A)[f"source/{A}-full-document.json"]["state"] == "failed"
    assert not ops.mount.layout.document(A).exists()
    assert not ops.mount.layout.file(A, "-content.md").exists()


def test_a_listed_pdf_source_leaves_the_pdf_unrecorded(
    ops: Session, records: Records
) -> None:
    records.extra = {"openAccessPdf": {"url": "https://example.org/a.pdf"}}
    ops.mount.background.jobs.add([f"detail:{A}"])
    drain(ops.mount)
    assert f"{A}.pdf" not in assets(ops, A)
    assert f"{A}.pdf" in names(ops, f"/papers/{A}")


def test_the_same_text_again_leaves_the_markdown_untouched(
    ops: Session, records: Records
) -> None:
    records.documents[A] = TEXT
    for _ in range(2):
        ops.mount.background.jobs.add([f"fulltext:{A}"])
        drain(ops.mount)
        final = ops.mount.layout.file(A, "-content.md")
        os.utime(final, ns=(1, 1))
    assert final.stat().st_mtime_ns == 1
    assert records.texts == [A, A]
