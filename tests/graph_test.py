import errno
import json
import re
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path
from typing import Any

import httpx2
import pytest

from conftest import Fake
from fs_test import POINT, RECORD, A, errno_of, label, names, slurp
from scholarfs.fs.session import Session
from scholarfs.jobs.execute import execute
from scholarfs.jobs.wanted import wanted
from scholarfs.nodes.assemble import assemble
from scholarfs.settings.limits import Limits
from scholarfs.settings.model import Settings
from scholarfs.state.store import Store
from scholarfs.store.keep import keep

START = datetime(2026, 12, 8, 10, 0, tzinfo=UTC)
REFS = f"/papers/{A}/references"
CITED = f"/papers/{A}/cited-by"
BIB = f"/papers/{A}/{A}-references.bib"


class Graph:
    """A fake S2 citation graph with offset pages; it logs each page request."""

    def __init__(self, count: int) -> None:
        self.count = count
        self.asked: list[tuple[str, int]] = []
        self.status = 200
        self.known = {A}

    def ids(self) -> list[str]:
        return [f"{i:040x}" for i in range(1, self.count + 1)]

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        *_, key, endpoint = request.url.path.split("/")
        if endpoint not in {"references", "citations"}:
            return httpx2.Response(200, json={"recommendedPapers": []})
        offset = int(request.url.params["offset"])
        limit = int(request.url.params["limit"])
        self.asked.append((endpoint, offset))
        if self.status != 200:
            return httpx2.Response(self.status, json={"error": "down"})
        if key not in self.known:
            return httpx2.Response(404, json={"error": "no such paper"})
        side = "citedPaper" if endpoint == "references" else "citingPaper"
        rows = [
            {side: {"paperId": i, "title": f"Work {i[-4:]}"}, "isInfluential": False}
            for i in self.ids()[offset : offset + limit]
        ]
        body: dict[str, Any] = {"offset": offset, "data": rows}
        if offset + limit < self.count:
            body["next"] = offset + limit
        return httpx2.Response(200, json=body)


class World:
    """One data directory that mounts can open in turn, with a settable clock."""

    def __init__(self, root: Path, fake: Fake, graph: Graph, size: int) -> None:
        self.root = root
        self.fake = fake
        self.graph = graph
        self.settings = Settings(limits=Limits(page_size=size))
        self.now = START

    def open(self) -> Session:
        store = Store(self.root / "data", clock=lambda: self.now)
        mount = assemble(store, self.fake(self.graph), self.settings, point=Path(POINT))
        return Session(mount, owner=(1000, 1000), mtime=1, invalidate=lambda _: None)


def close(ops: Session) -> None:
    ops.mount.background.jobs.stop()
    ops.mount.pdfs.close()
    ops.mount.store.close()


def opened(world: World) -> Iterator[Session]:
    ops = world.open()
    keep(ops.mount.layout, [RECORD | {"citationCount": 5000, "referenceCount": 5}])
    label(ops, A)
    yield ops
    close(ops)


@pytest.fixture
def small(tmp_path: Path, fake: Fake) -> World:
    return World(tmp_path, fake, Graph(5), size=2)


@pytest.fixture
def ops(small: World) -> Iterator[Session]:
    yield from opened(small)


def drain(ops: Session) -> None:
    for name in list(ops.mount.background.jobs.slots):
        ops.mount.background.jobs.perform(partial(execute, ops.mount), name)


def status(ops: Session, top: str) -> dict[str, Any]:
    found: dict[str, Any] = json.loads(slurp(ops, f"{top}/status.json")[0])
    return found


def papers(ops: Session, path: str) -> list[str]:
    return sorted(n for n in names(ops, path) if not n.startswith("@") and "." not in n)


def cited(data: bytes) -> list[str]:
    return re.findall(r"s2paperid = \{([0-9a-f]{40})\}", data.decode())


def test_a_listing_sends_one_request_and_a_page_lookup_sends_none(
    tmp_path: Path, fake: Fake
) -> None:
    world = World(tmp_path, fake, Graph(5000), size=100)
    for ops in opened(world):
        graph = world.graph
        listed = names(ops, CITED)
        assert graph.asked == [("citations", 0)]
        assert {"@next", "@page", "status.json"} <= set(listed)
        assert "@prev" not in listed
        assert len(papers(ops, CITED)) == 100
        assert ops.readlink(f"{CITED}/@next") == f"{POINT}{CITED}/@page/0002"
        third = f"{CITED}/@page/0003"
        ops.getattr(third)
        assert graph.asked == [("citations", 0)]
        listed = names(ops, third)
        assert graph.asked == [("citations", 0), ("citations", 200)]
        assert {"@next", "@prev"} <= set(listed)
        assert ops.readlink(f"{third}/@prev") == f"{POINT}{CITED}/@page/0002"
        found = status(ops, CITED)
        assert (found["state"], found["pages"]) == ("partial", [1, 3])
        assert (found["edges"], found["reported_count"]) == (200, 5000)
        assert names(ops, f"{CITED}/@page") == ["0001", "0003"]
        assert len(graph.asked) == 2


def test_each_linked_paper_resolves_without_a_request(
    ops: Session, small: World
) -> None:
    first = papers(ops, REFS)[0]
    key = small.graph.ids()[0]
    assert ops.readlink(f"{REFS}/{first}") == f"{POINT}/papers/{key}"
    ops.getattr(f"/papers/{key}")
    assert small.graph.asked == [("references", 0)]


@pytest.mark.parametrize("name", ["0000", "3", "00a1", "@next"])
def test_a_page_that_cannot_exist_is_not_found(ops: Session, name: str) -> None:
    assert errno_of(ops.getattr, f"{REFS}/@page/{name}") == errno.ENOENT


def test_a_page_that_is_not_saved_is_not_found_by_a_lookup(
    ops: Session, small: World
) -> None:
    assert errno_of(ops.getattr, f"{REFS}/@page/0002/@prev") == errno.ENOENT
    assert errno_of(ops.getattr, f"{REFS}/@next") == errno.ENOENT
    assert small.graph.asked == []


def test_a_partial_list_survives_a_remount_and_resumes_without_duplicates(
    small: World,
) -> None:
    graph = small.graph
    for ops in opened(small):
        names(ops, REFS)
        graph.status = 503
        ops.mount.background.jobs.add([f"references:{A}"])
        drain(ops)
        assert list(ops.mount.background.jobs.slots) == [f"references:{A}"]
    ops = small.open()
    try:
        assert graph.asked[0] == ("references", 0)
        asked = len(graph.asked)
        saved = slurp(ops, BIB)[0]
        assert b"; partial; saved pages 1 of size 2;" in saved
        assert sorted(cited(saved)) == graph.ids()[:2]
        assert papers(ops, REFS) == [f"{i} - Work {i[-4:]}" for i in graph.ids()[:2]]
        assert status(ops, REFS)["state"] == "partial"
        assert len(graph.asked) == asked
        graph.status = 200
        assert wanted(ops.mount.layout, A) == [
            f"detail:{A}",
            f"fulltext:{A}",
            f"references:{A}",
        ]
        ops.mount.background.jobs.add([f"references:{A}"])
        drain(ops)
        assert graph.asked[asked:] == [("references", 2), ("references", 4)]
        done = slurp(ops, BIB)[0]
        assert b"; complete; saved pages 1, 2, 3 of size 2;" in done
        assert cited(done) == graph.ids()
        found = status(ops, REFS)
        assert (found["state"], found["edges"], found["pages"]) == (
            "complete",
            5,
            [1, 2, 3],
        )
        assert f"references:{A}" not in wanted(ops.mount.layout, A)
        record = json.loads(ops.mount.layout.file(A, "-manifest.json").read_bytes())
        entry = record["assets"][f"{A}-references.bib"]
        assert (entry["origin"], entry["media_type"]) == (
            "semantic-scholar",
            "application/x-bibtex",
        )
    finally:
        close(ops)


def test_a_new_page_updates_a_stored_bibliography(ops: Session, small: World) -> None:
    ops.mount.background.jobs.add([f"references:{A}"])
    drain(ops)
    stored = ops.mount.layout.file(A, "-references.bib")
    assert len(cited(stored.read_bytes())) == 5
    small.graph.count = 7
    small.now += timedelta(seconds=small.settings.limits.graph_ttl + 1)
    names(ops, f"{REFS}/@page/0003")
    assert len(cited(stored.read_bytes())) == 6


def test_an_old_page_is_fetched_again_and_kept_when_that_fails(
    ops: Session, small: World
) -> None:
    graph = small.graph
    names(ops, REFS)
    names(ops, REFS)
    assert graph.asked == [("references", 0)]
    small.now += timedelta(seconds=small.settings.limits.graph_ttl + 1)
    graph.status = 503
    assert len(papers(ops, REFS)) == 2
    assert len(graph.asked) > 1
    journal = [json.loads(line) for line in ops.mount.journal.text().splitlines()]
    assert [(r["path"], r["errno"]) for r in journal] == [(f"{REFS}/@page/0001", "EIO")]
    assert "kept the saved page" in journal[0]["message"]
    graph.status = 200
    asked = len(graph.asked)
    names(ops, REFS)
    assert graph.asked[asked:] == [("references", 0)]
    names(ops, REFS)
    assert len(graph.asked) == asked + 1


def test_a_failed_first_page_is_an_error(ops: Session, small: World) -> None:
    small.graph.status = 503
    assert errno_of(ops.readdir, REFS, None) == errno.EIO
    assert status(ops, REFS)["state"] == "unfetched"


def test_another_page_size_fetches_the_page_again(small: World) -> None:
    for ops in opened(small):
        names(ops, REFS)
    small.settings = Settings(limits=Limits(page_size=3))
    ops = small.open()
    try:
        assert len(papers(ops, REFS)) == 3
        assert small.graph.asked == [("references", 0), ("references", 0)]
    finally:
        close(ops)


def test_an_empty_confirmed_list_is_complete(ops: Session, small: World) -> None:
    small.graph.count = 0
    assert papers(ops, REFS) == []
    assert b"; complete; saved pages 1 of size 2;" in slurp(ops, BIB)[0]
    assert status(ops, REFS)["state"] == "complete"
    ops.mount.background.jobs.add([f"references:{A}"])
    drain(ops)
    assert ops.mount.layout.file(A, "-references.bib").exists()
    assert f"references:{A}" not in wanted(ops.mount.layout, A)


def test_the_generated_bibliography_is_built_at_open_not_at_stat(
    ops: Session, small: World
) -> None:
    assert BIB.rsplit("/", 1)[1] not in names(ops, f"/papers/{A}")
    assert len(papers(ops, REFS)) == 2
    assert ops.getattr(BIB, None)["st_size"] == 0
    assert sorted(cited(slurp(ops, BIB)[0])) == small.graph.ids()[:2]


def test_references_that_s2_lacks_are_unavailable_and_not_wanted(
    ops: Session, small: World
) -> None:
    small.graph.known.clear()
    ops.mount.background.jobs.add([f"references:{A}"])
    drain(ops)
    assert not ops.mount.background.jobs.slots
    record = json.loads(ops.mount.layout.file(A, "-manifest.json").read_bytes())
    assert record["assets"][f"{A}-references.bib"]["state"] == "unavailable"
    assert not ops.mount.layout.file(A, "-references.bib").exists()
    assert f"references:{A}" not in wanted(ops.mount.layout, A)
    assert f"{A}-references.bib" not in names(ops, f"/papers/{A}")


def test_a_damaged_saved_page_is_fetched_again(ops: Session, small: World) -> None:
    names(ops, REFS)
    path = ops.mount.layout.edges(A, "references") / "0001.json"
    path.write_bytes(b"{not json")
    assert len(papers(ops, REFS)) == 2
    assert small.graph.asked == [("references", 0), ("references", 0)]
    assert json.loads(path.read_bytes())["offset"] == 0
