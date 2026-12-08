import errno
import os
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from typing import Any

import httpx2
import pytest

from conftest import Fake, recorded
from fs_test import POINT, errno_of, names, slurp
from pwcfs_test import START, World, close, read, tools
from scholarfs.fs.session import Session

TASK = "/paperswithcode.co/tasks/image-classification"
METHOD = "/paperswithcode.co/methods/transformer"
FEEDS = [
    "trending-last_week",
    "trending-last_month",
    "trending-all_time",
    "most_cited-last_week",
    "most_cited-last_month",
    "most_cited-all_time",
    "newest",
]


def missing(what: str) -> httpx2.Response:
    text = f"not_found: no {what}"
    body = {"isError": True, "content": [{"type": "text", "text": text}]}
    return httpx2.Response(200, json={"jsonrpc": "2.0", "id": 1, "result": body})


class Listing:
    """A ``list_papers`` of ``total`` rows over provider pages of 25."""

    def __init__(self, total: int, *, count: int | None = None) -> None:
        self.total = total
        self.count = total if count is None else count
        self.extra: list[dict[str, Any]] = []

    def __call__(self, args: dict[str, Any]) -> dict[str, Any]:
        page = args["page"]
        last = -(-self.total // 25)
        start = 25 * (page - 1)
        rows = [
            {"id": str(1000 + i), "title": f"Paper {1000 + i}"}
            for i in range(start, min(start + 25, self.total))
        ]
        return {
            "items": (self.extra if page == 1 else []) + rows,
            "next_page": page + 1 if page < last else None,
            "data": {"count": self.count, "applied_filters": args, "scope": "all"},
        }


def entity(kind: str, recorded_name: str, **changes: Any) -> Any:
    def answer(args: dict[str, Any]) -> dict[str, Any] | httpx2.Response:
        slug = args[kind]
        found = recorded(recorded_name)
        known = {found[kind]["slug"], *changes.get("synonyms", ())}
        if slug not in known:
            return missing(slug)
        return found

    return answer


@pytest.fixture
def world(tmp_path: Path, fake: Fake) -> World:
    found = World(tmp_path, fake)
    found.catalog.answers |= {
        "list_papers": Listing(30),
        "get_task": entity("task", "task", synonyms=["image-recognition"]),
        "get_method": entity("method", "method"),
        "list_tasks": lambda _: recorded("tasks"),
        "list_methods": lambda _: recorded("methods"),
    }
    return found


@pytest.fixture
def ops(world: World) -> Iterator[Session]:
    found = world.open()
    yield found
    close(found)


def papers(world: World) -> list[dict[str, Any]]:
    return [args for name, args in world.catalog.calls if name == "list_papers"]


@pytest.mark.parametrize("kind", ["tasks", "methods"])
def test_the_taxonomy_roots_list_without_a_request(
    ops: Session, world: World, kind: str
) -> None:
    assert names(ops, f"/paperswithcode.co/{kind}") == [*FEEDS, "index.tsv"]
    assert names(ops, f"/paperswithcode.co/trending-{kind}") == ["ranking.json"]
    assert world.catalog.seen == []


@pytest.mark.parametrize(
    ("feed", "order", "after"),
    [
        ("trending-last_week", "trending", "2026-12-02"),
        ("most_cited-last_month", "citation_count", "2026-11-09"),
        ("newest", "date_published", None),
    ],
)
def test_a_task_feed_asks_for_its_order_and_dates(
    ops: Session, world: World, feed: str, order: str, after: str | None
) -> None:
    names(ops, f"{TASK}/{feed}")
    asked = papers(world)[0]
    assert asked["task"] == "image-classification"
    assert (asked["order_by"], asked["order_direction"]) == (order, "desc")
    assert asked.get("published_after") == after
    assert asked.get("published_before") == (after and "2026-12-08")
    ranking = read(ops, f"{TASK}/{feed}/ranking.json")
    assert ranking["path"] == f"{TASK}/{feed}"
    assert ranking["sort"] == order
    assert ranking["scope"] == {"kind": "tasks", "entity": "image-classification"}


def test_entries_are_ranked_without_duplicates_or_malformed_ids(
    ops: Session, world: World
) -> None:
    listing = world.catalog.answers["list_papers"]
    assert isinstance(listing, Listing)
    listing.extra = [{"id": "1001", "title": "Twice"}, {"id": "../x", "title": "Bad"}]
    shown = names(ops, f"{METHOD}/newest")
    ranked = [n for n in shown if n[0].isdigit()]
    assert ranked[:2] == ["00000001 - 1001 - Twice", "00000002 - 1000 - Paper 1000"]
    assert len(ranked) == 30
    assert ranked[-1] == "00000030 - 1029 - Paper 1029"
    assert "@next" not in shown
    assert read(ops, f"{METHOD}/newest/ranking.json")["ids"][:2] == ["1001", "1000"]
    assert papers(world)[0]["method"] == "transformer"


def test_an_entry_resolves_by_its_id_whatever_its_rank_or_title(
    ops: Session, world: World
) -> None:
    feed = f"{TASK}/newest"
    assert ops.getattr(f"{feed}/00000077 - 1002 - An old title", None)
    assert errno_of(ops.getattr, f"{feed}/00000001 - 9999 - Gone") == errno.ENOENT
    assert errno_of(ops.getattr, f"{feed}/00000001 - x") == errno.ENOENT
    assert len(papers(world)) == 2


def test_later_pages_read_four_provider_pages_each(ops: Session, world: World) -> None:
    world.catalog.answers["list_papers"] = Listing(150)
    feed = f"{TASK}/newest"
    shown = names(ops, feed)
    assert len([n for n in shown if n[0].isdigit()]) == 100
    assert ops.readlink(f"{feed}/@next") == f"{POINT}{feed}/@page/0002"
    assert [a["page"] for a in papers(world)] == [1, 2, 3, 4]
    second = names(ops, f"{feed}/@page/0002")
    assert second[0] == "00000101 - 1100 - Paper 1100"
    assert len([n for n in second if n[0].isdigit()]) == 50
    assert ops.readlink(f"{feed}/@page/0002/@prev") == f"{POINT}{feed}"
    assert "@next" not in second
    assert [a["page"] for a in papers(world)] == [1, 2, 3, 4, 5, 6]
    assert names(ops, f"{feed}/@page") == ["0002"]
    assert read(ops, f"{feed}/@page/0002/ranking.json")["provider_pages"] == [5, 6]


@pytest.mark.parametrize("page", ["0000", "0026", "2", "abcd"])
def test_a_page_beyond_the_cap_is_absent(ops: Session, world: World, page: str) -> None:
    root = "/paperswithcode.co/tasks/newest/@page"
    assert errno_of(ops.getattr, f"{root}/{page}") == errno.ENOENT
    assert world.catalog.seen == []


def test_the_provider_cap_makes_the_last_page_partial(
    ops: Session, world: World
) -> None:
    world.catalog.answers["list_papers"] = Listing(2500, count=9000)
    last = f"{TASK}/newest/@page/0025"
    ranking = read(ops, f"{last}/ranking.json")
    assert (ranking["capped"], ranking["coverage"]) == (True, "partial")
    assert ranking["provider_count"] == 9000
    assert "@next" not in names(ops, last)
    assert ops.readlink(f"{last}/@prev") == f"{POINT}{TASK}/newest/@page/0024"


def test_a_feed_is_kept_for_the_list_age_and_stale_after_a_failed_rebuild(
    ops: Session, world: World
) -> None:
    feed = f"{TASK}/trending-last_week"
    first = names(ops, feed)
    asked = len(papers(world))
    world.now += timedelta(minutes=29)
    assert names(ops, feed) == first
    assert len(papers(world)) == asked
    world.now += timedelta(minutes=2)
    names(ops, feed)
    assert len(papers(world)) == 2 * asked
    assert papers(world)[-1]["published_after"] == "2026-12-02"
    world.now = START + timedelta(hours=14)
    names(ops, feed)
    assert papers(world)[-1]["published_after"] == "2026-12-03"
    world.now += timedelta(days=1)
    world.catalog.refuse = httpx2.Response(503)
    assert names(ops, feed) == first
    assert read(ops, f"{feed}/ranking.json")["stale"]["errno"] == errno.EIO


def test_a_root_feed_keeps_papers_with_a_tag_within_a_lookup_budget(
    ops: Session, world: World
) -> None:
    listing = Listing(12)
    listing.extra = [{"id": "755", "title": "Attention Is All You Need"}]
    world.catalog.answers["list_papers"] = listing
    shown = names(ops, "/paperswithcode.co/tasks/most_cited-all_time")
    assert [n for n in shown if n[0].isdigit()] == [
        "00000001 - 755 - Attention Is All You Need"
    ]
    assert "task" not in papers(world)[0]
    assert tools(world).count("get_paper_info") == 10
    ranking = read(ops, "/paperswithcode.co/tasks/most_cited-all_time/ranking.json")
    assert ranking["coverage"] == "partial"
    assert len(ranking["unresolved"]) == 12
    assert "note" not in ranking


def test_the_root_trending_feed_states_the_provider_trend_window(
    ops: Session,
) -> None:
    ranking = read(ops, "/paperswithcode.co/methods/trending-all_time/ranking.json")
    assert ranking["note"].startswith("the provider's trend order")


def test_one_paper_in_two_feeds_opens_one_record(ops: Session, world: World) -> None:
    listing = Listing(0)
    listing.extra = [{"id": "755", "title": "Attention"}]
    world.catalog.answers["list_papers"] = listing
    for feed in ("newest", "trending-last_week"):
        path = f"{TASK}/{feed}/00000001 - 755 - Attention/pwc-755-stats.json"
        assert b'"pwc_id": "755"' in slurp(ops, path)[0]
    assert tools(world).count("get_paper_info") == 1


def test_a_task_directory_has_its_metadata_relations_and_feeds(
    ops: Session, world: World
) -> None:
    shown = names(ops, TASK)
    fixed = {"metadata.json", "description.md", "parents", "children", "datasets"}
    assert fixed | set(FEEDS) == set(shown)
    assert read(ops, f"{TASK}/metadata.json")["task"]["paper_count"] == 3543
    assert slurp(ops, f"{TASK}/description.md")[0].startswith(b"# Image Classification")
    child = names(ops, f"{TASK}/children")[0]
    assert ops.readlink(f"{TASK}/children/{child}") == (
        f"{POINT}/paperswithcode.co/tasks/{child}"
    )
    assert names(ops, "/paperswithcode.co/tasks")[0] == "image-classification"
    assert tools(world) == ["get_task"]


def test_a_method_links_its_source_paper(ops: Session) -> None:
    assert ops.readlink(f"{METHOD}/source") == f"{POINT}/paperswithcode.co/papers/755"
    assert "parents" not in names(ops, METHOD)


def test_a_synonym_links_to_the_canonical_directory(ops: Session) -> None:
    alias = "/paperswithcode.co/tasks/image-recognition"
    assert ops.readlink(alias) == f"{POINT}{TASK}"
    assert "image-recognition" not in names(ops, "/paperswithcode.co/tasks")


@pytest.mark.parametrize("name", ["Bad Slug", "a.b", "x~y", "-x"])
def test_a_malformed_name_is_absent_without_a_request(
    ops: Session, world: World, name: str
) -> None:
    assert errno_of(ops.getattr, f"/paperswithcode.co/tasks/{name}") == errno.ENOENT
    assert world.catalog.seen == []


def test_an_unknown_slug_or_wrong_id_is_absent(ops: Session) -> None:
    assert errno_of(ops.getattr, "/paperswithcode.co/tasks/no-such-task") == (
        errno.ENOENT
    )
    assert errno_of(ops.getattr, f"{TASK}~999") == errno.ENOENT
    assert ops.getattr(f"{TASK}~1", None)


def test_a_slug_that_is_a_feed_name_takes_its_id(ops: Session, world: World) -> None:
    named = recorded("task")
    named["task"] |= {"slug": "newest", "id": "77"}
    world.catalog.answers["get_task"] = lambda _: named
    assert "metadata.json" in names(ops, "/paperswithcode.co/tasks/newest~77")
    shown = names(ops, "/paperswithcode.co/tasks")
    assert "newest~77" in shown
    assert shown.count("newest") == 1


def test_the_task_index_lists_the_taxonomy_by_area(ops: Session, world: World) -> None:
    lines = slurp(ops, "/paperswithcode.co/tasks/index.tsv")[0].decode().splitlines()
    assert lines[0].split("\t") == [
        "area",
        "slug",
        "name",
        "level",
        "paper_count",
        "benchmark_count",
    ]
    assert lines[1].split("\t")[:3] == [
        "Audio",
        "audio-editing",
        "Audio and Speech Editing",
    ]
    assert world.catalog.calls == [
        ("list_tasks", {"group_by_area": True, "visible_only": True})
    ]


def test_the_method_index_puts_resolved_methods_first(ops: Session) -> None:
    names(ops, METHOD)
    lines = slurp(ops, "/paperswithcode.co/methods/index.tsv")[0].decode().splitlines()
    assert lines[0].startswith("# coverage: partial; list_methods page 1")
    assert lines[2].split("\t")[0] == "transformer"
    assert lines[2].endswith("\tresolved")
    assert lines[3].endswith("\tlist_methods")


@pytest.mark.parametrize("kind", ["tasks", "methods"])
def test_trending_entities_explain_the_missing_coverage(
    ops: Session, kind: str
) -> None:
    ranking = read(ops, f"/paperswithcode.co/trending-{kind}/ranking.json")
    assert (ranking["coverage"], ranking["ids"]) == ("unavailable", [])
    assert ranking["source"] == "derived_from_mcp"
    assert ranking["entity_trend_tool"] is None
    assert "list_papers" in ranking["advertised_tools"]


def test_the_feed_cache_stays_under_the_library(ops: Session, world: World) -> None:
    names(ops, f"{TASK}/newest")
    saved = list((world.root / "data").rglob("0001.json"))
    assert len(saved) == 1
    assert os.path.commonpath([saved[0], world.root / "data"]) == str(
        world.root / "data"
    )


def test_a_method_without_a_well_formed_source_paper_has_no_link(
    ops: Session, world: World
) -> None:
    named = recorded("method")
    named["method"] |= {"source_paper_id": None}
    world.catalog.answers["get_method"] = lambda _: named
    assert "source" not in names(ops, METHOD)


def test_a_root_feed_skips_a_malformed_row_without_a_lookup(
    ops: Session, world: World
) -> None:
    listing = Listing(0)
    listing.extra = [{"id": "../x", "title": "Bad"}, {"id": "755", "title": "A"}]
    world.catalog.answers["list_papers"] = listing
    ranking = read(ops, "/paperswithcode.co/tasks/newest/ranking.json")
    assert (ranking["ids"], ranking["unresolved"]) == (["755"], [])
    assert tools(world).count("get_paper_info") == 1


def test_a_ranking_that_changes_between_listings_is_read_whole(
    ops: Session, world: World
) -> None:
    listing = Listing(12)
    world.catalog.answers["list_papers"] = listing
    path = "/paperswithcode.co/tasks/newest/ranking.json"
    assert ops.getattr(path, None)["st_size"] == 0
    assert slurp(ops, path)[1]
    assert read(ops, path)["unresolved"]
