import copy
import errno
import json
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx2
import pytest

from conftest import Catalog, Fake, mcp, recorded
from fs_test import POINT, errno_of, names, slurp
from scholarfs.fs.session import Session
from scholarfs.nodes.assemble import assemble
from scholarfs.settings.model import Settings
from scholarfs.state.store import Store

T = "204e3073870fae3d05bcbc2f6a8e263d9b72e776"  # pragma: allowlist secret
ROOT = "/paperswithcode.co/papers"
PAPER = f"{ROOT}/755"
START = datetime(2026, 12, 8, 10, 0, tzinfo=UTC)
TRANSFORMER = {
    "paperId": T,
    "title": "Attention is All you Need",
    "year": 2017,
    "externalIds": {"ArXiv": "1706.03762", "CorpusId": 13756489},
}


class Scholar:
    """A fake S2 that answers batch lookups by external ID."""

    def __init__(self) -> None:
        self.asked: list[str] = []
        self.rows: dict[str, dict[str, Any]] = {"ARXIV:1706.03762": TRANSFORMER}

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        if request.url.path != "/graph/v1/paper/batch":
            return httpx2.Response(404, json={"error": "not found"})
        ids = json.loads(request.content)["ids"]
        self.asked.extend(ids)
        return httpx2.Response(200, json=[self.rows.get(i) for i in ids])


class World:
    """A library with a fake S2 and a fake PwC catalog, and a settable clock."""

    def __init__(self, root: Path, fake: Fake) -> None:
        self.root = root
        self.fake = fake
        self.scholar = Scholar()
        self.catalog = Catalog()
        self.now = START
        self.catalog.answers = {
            "get_paper_info": self.info,
            "get_paper_evaluations": lambda _: recorded("evaluations"),
            "get_paper_lineage": lambda _: recorded("lineage"),
            "get_related_papers": lambda _: self.related(),
            "read_paper": lambda args: {
                "paper": args["paper"],
                "markdown": "# Attention\n",
                "truncated": False,
                "next_cursor": None,
            },
        }

    @staticmethod
    def info(args: dict[str, Any]) -> dict[str, Any] | httpx2.Response:
        if args["paper"] in {"755", "1706.03762"}:
            return recorded("paper")
        text = f"not_found: no paper {args['paper']}"
        body = {"isError": True, "content": [{"type": "text", "text": text}]}
        return httpx2.Response(200, json={"jsonrpc": "2.0", "id": 1, "result": body})

    @staticmethod
    def related() -> dict[str, Any]:
        found = recorded("related")
        found["items"].append({"id": "../9", "title": "Escape"})
        return found

    def open(self) -> Session:
        store = Store(self.root / "data", clock=lambda: self.now)
        mount = assemble(
            store,
            self.fake(self.scholar),
            Settings(),
            point=Path(POINT),
            pwc=mcp(self.catalog),
        )
        return Session(mount, owner=(1000, 1000), mtime=1, invalidate=lambda _: None)


def close(ops: Session) -> None:
    ops.mount.background.jobs.stop()
    ops.mount.pdfs.close()
    ops.mount.store.close()


@pytest.fixture
def world(tmp_path: Path, fake: Fake) -> World:
    return World(tmp_path, fake)


@pytest.fixture
def ops(world: World) -> Iterator[Session]:
    found = world.open()
    yield found
    close(found)


def read(ops: Session, path: str) -> Any:
    return json.loads(slurp(ops, path)[0])


def tools(world: World) -> list[str]:
    return [name for name, _ in world.catalog.calls]


def test_the_root_and_an_empty_paper_list_send_no_request(
    ops: Session, world: World
) -> None:
    assert "paperswithcode.co" in names(ops, "/")
    assert names(ops, "/paperswithcode.co") == [
        "papers",
        "tasks",
        "trending-tasks",
        "methods",
        "trending-methods",
    ]
    assert names(ops, ROOT) == []
    assert world.catalog.seen == []


@pytest.mark.parametrize("name", ["abc", "7" * 13, "..", "-1"])
def test_a_malformed_catalog_id_is_absent_without_a_request(
    ops: Session, world: World, name: str
) -> None:
    assert errno_of(ops.getattr, f"{ROOT}/{name}") == errno.ENOENT
    assert world.catalog.seen == []


def test_an_unknown_catalog_id_is_not_found(ops: Session, world: World) -> None:
    assert errno_of(ops.getattr, f"{ROOT}/999") == errno.ENOENT
    assert tools(world) == ["get_paper_info"]


def test_a_paper_directory_costs_one_request_and_is_cached(
    world: World,
) -> None:
    ops = world.open()
    try:
        listed = names(ops, PAPER)
        assert {
            "pwc-755-metadata.json",
            "pwc-755-abstract.md",
            "pwc-755-preview.md",
            "pwc-755-stats.json",
            "pwc-755-repositories.json",
            "pwc-755-resources.json",
            "pwc-755-evaluations.json",
            "pwc-755-evaluations.md",
            "pwc-755-content.md",
            "pwc-755-match.json",
            "pwc-755-manifest.json",
            "tasks",
            "methods",
            "lineage",
            "related",
            "semantic_scholar",
        } == set(listed)
        assert world.catalog.calls == [
            (
                "get_paper_info",
                {"paper": "755", "include_resources": True, "repo_limit": 10},
            )
        ]
        stats = read(ops, f"{PAPER}/pwc-755-stats.json")
        assert (stats["pwc_id"], stats["code_repository_count"]) == ("755", 593)
        assert (
            read(ops, f"{PAPER}/pwc-755-metadata.json")["fetched"]
            == "2026-12-08T10:00:00Z"
        )
        assert slurp(ops, f"{PAPER}/pwc-755-abstract.md")[0].startswith(
            b"# Attention Is All You Need\n\n"
        )
        assert read(ops, f"{PAPER}/pwc-755-match.json")["state"] == "unchecked"
    finally:
        close(ops)
    ops = world.open()
    try:
        assert names(ops, ROOT) == ["755"]
        names(ops, PAPER)
        assert tools(world) == ["get_paper_info"]
    finally:
        close(ops)


def test_tags_link_to_their_catalog_directories(ops: Session) -> None:
    assert "machine-translation" in names(ops, f"{PAPER}/tasks")
    target = ops.readlink(f"{PAPER}/tasks/machine-translation")
    assert target == f"{POINT}/paperswithcode.co/tasks/machine-translation"
    assert (
        ops.readlink(f"{PAPER}/methods/adam")
        == f"{POINT}/paperswithcode.co/methods/adam"
    )


def test_related_papers_link_by_catalog_id_and_skip_malformed_ids(
    ops: Session, world: World
) -> None:
    listed = names(ops, f"{PAPER}/related")
    assert (
        "227 - Effective Approaches to Attention-based Neural Machine Trans" in listed
    )
    assert not any("Escape" in n for n in listed)
    first = next(n for n in listed if n.startswith("227 "))
    assert ops.readlink(f"{PAPER}/related/{first}") == f"{POINT}{ROOT}/227"
    names(ops, f"{PAPER}/related")
    assert ("get_related_papers", {"paper": "755", "limit": 20}) in world.catalog.calls
    assert tools(world).count("get_related_papers") == 1
    assert names(ops, f"{PAPER}/lineage") == ["predecessors", "successors"]
    assert names(ops, f"{PAPER}/lineage/successors") == []


def test_evaluations_and_content_are_fetched_at_open_and_saved(
    ops: Session, world: World
) -> None:
    names(ops, PAPER)
    assert tools(world) == ["get_paper_info"]
    table = slurp(ops, f"{PAPER}/pwc-755-evaluations.md")[0].decode()
    assert "SigLIP 2 (g/16)" in table
    assert read(ops, f"{PAPER}/pwc-755-evaluations.json")["coverage"] == "complete"
    assert slurp(ops, f"{PAPER}/pwc-755-content.md")[0] == b"# Attention\n"
    slurp(ops, f"{PAPER}/pwc-755-content.md")
    assert tools(world) == ["get_paper_info", "get_paper_evaluations", "read_paper"]
    assets = read(ops, f"{PAPER}/pwc-755-manifest.json")["assets"]
    assert set(assets) == {"record.json", "evaluations.json", "content.md"}


def test_semantic_scholar_shows_the_matched_paper_and_links_back(
    ops: Session, world: World
) -> None:
    listed = names(ops, f"{PAPER}/semantic_scholar")
    assert {f"{T}-metadata.json", f"{T}.bib", "references", "cited-by"} <= set(listed)
    assert "paperswithcode" not in listed
    assert world.scholar.asked == ["ARXIV:1706.03762"]
    row = read(ops, f"{PAPER}/pwc-755-match.json")
    assert (row["state"], row["s2"]) == ("matched", T)
    assert "paperswithcode" in names(ops, f"/papers/{T}")
    assert ops.readlink(f"/papers/{T}/paperswithcode") == f"{POINT}{PAPER}"
    names(ops, f"{PAPER}/semantic_scholar")
    assert world.scholar.asked == ["ARXIV:1706.03762"]


def test_a_different_s2_arxiv_id_is_a_conflict(ops: Session, world: World) -> None:
    world.scholar.rows["ARXIV:1706.03762"] = TRANSFORMER | {
        "externalIds": {"ArXiv": "1801.00001"}
    }
    assert names(ops, f"{PAPER}/semantic_scholar") == []
    row = read(ops, f"{PAPER}/pwc-755-match.json")
    assert (row["state"], row["s2"]) == ("conflict", T)
    assert "paperswithcode" not in names(ops, f"/papers/{T}")


def test_an_s2_paper_finds_its_record_by_lookup(ops: Session, world: World) -> None:
    ops.readlink("/paperid/ARXIV:1706.03762")
    assert "paperswithcode" not in names(ops, f"/papers/{T}")
    assert world.catalog.seen == []
    assert ops.readlink(f"/papers/{T}/paperswithcode") == f"{POINT}{PAPER}"
    assert world.catalog.calls == [
        (
            "get_paper_info",
            {"paper": "1706.03762", "include_resources": True, "repo_limit": 10},
        )
    ]
    assert "paperswithcode" in names(ops, f"/papers/{T}")
    names(ops, PAPER)
    assert tools(world) == ["get_paper_info"]
    assert read(ops, f"{PAPER}/pwc-755-match.json")["s2"] == T


def test_an_s2_paper_absent_from_the_catalog_has_no_link(
    ops: Session, world: World
) -> None:
    world.scholar.rows["ARXIV:2001.00001"] = TRANSFORMER | {
        "paperId": "1" * 40,
        "externalIds": {"ArXiv": "2001.00001"},
    }
    ops.readlink("/paperid/ARXIV:2001.00001")
    assert errno_of(ops.getattr, f"/papers/{'1' * 40}/paperswithcode") == errno.ENOENT
    assert errno_of(ops.getattr, f"/papers/{'1' * 40}/paperswithcode") == errno.ENOENT
    assert tools(world) == ["get_paper_info"]


def test_an_old_record_is_kept_when_the_refresh_fails(
    ops: Session, world: World
) -> None:
    names(ops, PAPER)
    world.now += timedelta(seconds=ops.mount.settings.cache.detail_cache_ttl + 1)
    world.catalog.refuse = httpx2.Response(503, json={"error": "down"})
    stale = read(ops, f"{PAPER}/pwc-755-metadata.json")["stale"]
    assert stale["errno"] == errno.EIO
    journal = [json.loads(line) for line in ops.mount.journal.text().splitlines()]
    assert [(r["path"], r["errno"], r["provider"]) for r in journal] == [
        (PAPER, "EIO", "paperswithcode.co")
    ]
    asked = len(world.catalog.seen)
    names(ops, PAPER)
    assert len(world.catalog.seen) == asked


def test_a_failed_first_fetch_answers_again_without_a_request(
    ops: Session, world: World
) -> None:
    world.catalog.refuse = httpx2.Response(503, json={"error": "down"})
    assert errno_of(ops.getattr, PAPER) == errno.EIO
    asked = len(world.catalog.seen)
    assert errno_of(ops.getattr, PAPER) == errno.EIO
    assert len(world.catalog.seen) == asked


def test_control_stats_count_both_hosts(ops: Session) -> None:
    names(ops, PAPER)
    hosts = read(ops, "/.paperfs/stats.json")["hosts"]
    assert set(hosts) == {"api.semanticscholar.org", "paperswithcode.co"}
    assert hosts["paperswithcode.co"]["requests"] >= 1


def test_the_preview_lists_the_record_fields(ops: Session) -> None:
    assert slurp(ops, f"{PAPER}/pwc-755-preview.md")[0].decode() == (
        "# Attention Is All You Need\n"
        "\n"
        "- Authors: Ashish Vaswani, Noam Shazeer, Niki Parmar, Jakob Uszkoreit,"
        " Llion Jones, Aidan N. Gomez\n"
        "- Published: 2017-06-12\n"
        "- arXiv: 1706.03762\n"
        "- Tasks: Constituency Parsing, Language Modeling, Machine Translation\n"
        "- Methods: Adam, BLEU, BPE, CNN, Convolution, Dropout\n"
        "- Links: <https://arxiv.org/abs/1706.03762v7>,"
        " <https://arxiv.org/pdf/1706.03762v7.pdf>\n"
        "- Papers with Code: <https://paperswithcode.co/paper/755>\n"
        "\n"
        "Source: Papers with Code MCP `get_paper_info`.\n"
    )


def test_the_preview_names_missing_fields(world: World) -> None:
    empty = dict.fromkeys(
        ("title", "authors", "published", "arxiv_id", "url", "pdf_url", "tasks")
    )
    paper = {"paper": {**recorded("paper")["paper"], **empty, "methods": []}}
    world.catalog.answers["get_paper_info"] = lambda _: paper
    ops = world.open()
    try:
        found = slurp(ops, f"{PAPER}/pwc-755-preview.md")[0].decode()
    finally:
        close(ops)
    assert found.splitlines()[:9] == [
        "# Untitled",
        "",
        "- Authors: none",
        "- Published: unknown",
        "- arXiv: none",
        "- Tasks: none",
        "- Methods: none",
        "- Links: none",
        "- Papers with Code: <https://paperswithcode.co/paper/755>",
    ]


def test_a_record_with_a_malformed_tag_slug_skips_it(world: World) -> None:
    paper = copy.deepcopy(recorded("paper"))
    paper["paper"]["tasks"].append({"id": "1", "name": "Bad", "slug": "../etc"})
    world.catalog.answers["get_paper_info"] = lambda _: paper
    ops = world.open()
    try:
        assert "../etc" not in names(ops, f"{PAPER}/tasks")
        assert len(names(ops, f"{PAPER}/tasks")) == 3
    finally:
        close(ops)


def test_a_failed_s2_lookup_stays_pending_and_is_tried_again(
    world: World, fake: Fake
) -> None:
    down = Scholar()
    world.fake = lambda _: fake(lambda _: httpx2.Response(503, json={"error": "down"}))
    ops = world.open()
    try:
        assert names(ops, f"{PAPER}/semantic_scholar") == []
        assert read(ops, f"{PAPER}/pwc-755-match.json")["state"] == "pending"
    finally:
        close(ops)
    world.fake = lambda _: fake(down)
    ops = world.open()
    try:
        assert f"{T}.bib" in names(ops, f"{PAPER}/semantic_scholar")
        assert down.asked == ["ARXIV:1706.03762"]
    finally:
        close(ops)


@pytest.mark.parametrize(
    ("change", "asked"),
    [
        ({"in_catalog": False}, []),
        ({"paper": {**recorded("paper")["paper"], "arxiv_id": None}}, []),
        (
            {"paper": {**recorded("paper")["paper"], "arxiv_id": "2001.00001"}},
            ["ARXIV:2001.00001"],
        ),
    ],
)
def test_a_record_without_an_s2_twin_is_no_match(
    world: World, change: dict[str, Any], asked: list[str]
) -> None:
    world.catalog.answers["get_paper_info"] = lambda _: recorded("paper") | change
    ops = world.open()
    try:
        assert names(ops, f"{PAPER}/semantic_scholar") == []
        assert read(ops, f"{PAPER}/pwc-755-match.json")["state"] == "no_match"
        assert world.scholar.asked == asked
    finally:
        close(ops)


def test_an_s2_paper_held_by_another_record_is_a_conflict(ops: Session) -> None:
    held = ops.mount.providers
    assert held is not None
    held.matches.put({"pwc": "9", "s2": T, "state": "matched"})
    assert names(ops, f"{PAPER}/semantic_scholar") == []
    row = read(ops, f"{PAPER}/pwc-755-match.json")
    assert (row["state"], row["s2"]) == ("conflict", T)


def test_a_failed_rendition_answers_again_without_a_request(
    ops: Session, world: World
) -> None:
    world.catalog.answers["read_paper"] = lambda args: {
        "paper": args["paper"],
        "markdown": "a",
        "truncated": True,
    }
    assert errno_of(slurp, ops, f"{PAPER}/pwc-755-content.md") == errno.EIO
    asked = tools(world).count("read_paper")
    assert errno_of(slurp, ops, f"{PAPER}/pwc-755-content.md") == errno.EIO
    assert tools(world).count("read_paper") == asked


def test_a_mount_without_providers_has_no_catalog_root(
    tmp_path: Path, fake: Fake
) -> None:
    store = Store(tmp_path / "data")
    mount = assemble(store, fake(Scholar()), Settings(), point=Path(POINT))
    ops = Session(mount, owner=(1000, 1000), mtime=1, invalidate=lambda _: None)
    try:
        assert "paperswithcode.co" not in names(ops, "/")
        assert errno_of(ops.getattr, PAPER) == errno.ENOENT
        assert set(read(ops, "/.paperfs/stats.json")["hosts"]) == {
            "api.semanticscholar.org"
        }
    finally:
        close(ops)
