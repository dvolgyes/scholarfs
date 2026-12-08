import errno
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from typing import Any

import httpx2
import pytest

from conftest import Fake
from fs_test import POINT, errno_of, names, slurp
from pwcfeed_test import entity
from pwcfs_test import World, close, read, tools
from scholarfs.fs.session import Session
from scholarfs.pwc.competition import competition
from scholarfs.pwc.datasetnames import datasetnames
from scholarfs.pwc.keyed import keyed
from scholarfs.pwc.metricslugs import metricslugs
from scholarfs.pwc.places import Places
from scholarfs.pwc.score import score

TASK = "/paperswithcode.co/tasks/image-classification"
SETS = f"{TASK}/datasets"
NET = f"{SETS}/imagenet"
REPO = "https://github.com/tensorflow/tensor2tensor"


def row(
    key: str | None, model: str, metrics: dict[str, Any], **more: Any
) -> dict[str, Any]:
    tasks = more.pop("tasks", ["1"])
    return {
        "id": key,
        "model_name": model,
        "harness": None,
        "metrics": metrics,
        "paper_id": "755",
        "paper_title": "Attention Is All You Need",
        "paper_arxiv_id": "1706.03762",
        "rank_scopes": [{"task_id": t, "rank": 7} for t in tasks],
        "split": None,
        "shots": None,
        "code_url": None,
        "source_url": None,
        "hf_model_url": None,
    } | more


def failure(text: str) -> httpx2.Response:
    body = {"isError": True, "content": [{"type": "text", "text": text}]}
    return httpx2.Response(200, json={"jsonrpc": "2.0", "id": 1, "result": body})


class Board:
    """A ``get_benchmark`` dataset whose pages and failures a test sets."""

    def __init__(self, pages: list[list[dict[str, Any]]], **directions: str) -> None:
        self.pages = pages
        self.directions = directions or {"Accuracy": "higher"}
        self.down: set[int] = set()
        self.key: str | None = None

    def __call__(self, args: dict[str, Any]) -> dict[str, Any] | httpx2.Response:
        page = args["page"]
        if page in self.down:
            return failure("upstream_error: page lost")
        last = len(self.pages)
        return {
            "benchmark": {
                "id": self.key or args["benchmark"],
                "slug": "imagenet",
                "name": "ImageNet",
            },
            "evaluation_count": sum(map(len, self.pages)),
            "evaluations": self.pages[page - 1],
            "metric_directions": self.directions,
            "page": page,
            "next_page": page + 1 if page < last else None,
            "metric_note": None,
            "ranking_note": "ranks are per task",
        }


DATASETS = [
    {"id": "10", "slug": "imagenet", "name": "ImageNet", "introducing_paper_id": "755"},
    {"id": "11", "slug": "imagenet-real", "name": "ImageNet ReaL", "split": "ReaL"},
]


@pytest.fixture
def world(tmp_path: Path, fake: Fake) -> World:
    found = World(tmp_path, fake)
    found.catalog.answers |= {
        "get_task": entity("task", "task", synonyms=["image-recognition"]),
        "list_benchmarks": lambda _: {"items": DATASETS, "next_page": None},
        "get_benchmark": Board([[row("1", "Base", {"Accuracy": 80.0})]]),
    }
    return found


@pytest.fixture
def ops(world: World) -> Iterator[Session]:
    found = world.open()
    yield found
    close(found)


def boards(world: World, board: Board) -> None:
    world.catalog.answers["get_benchmark"] = board


def asked(world: World, tool: str) -> list[dict[str, Any]]:
    return [args for name, args in world.catalog.calls if name == tool]


def text(ops: Session, path: str) -> str:
    return slurp(ops, path)[0].decode()


def test_a_task_lists_its_datasets_without_a_board_request(
    ops: Session, world: World
) -> None:
    assert "datasets" in names(ops, TASK)
    assert names(ops, SETS) == ["imagenet", "imagenet-real"]
    assert set(names(ops, NET)) == {
        "metadata.json",
        "description.md",
        "metrics",
        "unattributed",
        "introducing_paper",
    }
    assert (
        ops.readlink(f"{NET}/introducing_paper")
        == f"{POINT}/paperswithcode.co/papers/755"
    )
    assert "Split: ReaL" in text(ops, f"{SETS}/imagenet-real/description.md")
    assert asked(world, "list_benchmarks") == [
        {
            "task": "1",
            "include_descendants": False,
            "order_by": "name",
            "page": 1,
            "limit": 25,
        }
    ]
    assert asked(world, "get_benchmark") == []


def test_a_board_ranks_only_the_rows_of_its_own_task_and_dataset(
    ops: Session, world: World
) -> None:
    boards(
        world,
        Board(
            [
                [
                    row("1", "Mine", {"Accuracy": 80.0}),
                    row("2", "Theirs", {"Accuracy": 99.0}, tasks=["2"]),
                    row("3", "Also mine", {"Accuracy": 70.0}),
                ]
            ]
        ),
    )
    board = f"{NET}/metrics/accuracy"
    assert sorted(names(ops, board)) == [
        "00000001 - 1 - Mine",
        "00000002 - 3 - Also mine",
        "leaderboard.md",
        "metric.json",
        "ranking.json",
        "unranked",
    ]
    ranking = read(ops, f"{board}/ranking.json")
    assert ranking["scope"]["task"] == {"id": "1", "slug": "image-classification"}
    assert ranking["scope"]["dataset"]["id"] == "10"
    assert ranking["ids"] == ["1", "3"]
    assert ranking["coverage"] == "complete"
    assert ranking["upstream_ranks"] == {"1": 7, "3": 7}
    assert names(ops, f"{NET}/unattributed") == []
    assert {a["benchmark"] for a in asked(world, "get_benchmark")} == {"10"}


def test_a_split_variant_has_its_own_board(ops: Session, world: World) -> None:
    names(ops, f"{NET}/metrics")
    names(ops, f"{SETS}/imagenet-real/metrics")
    assert [a["benchmark"] for a in asked(world, "get_benchmark")] == ["10", "11"]


def test_a_row_of_several_metrics_appears_on_each_board_in_its_direction(
    ops: Session, world: World
) -> None:
    boards(
        world,
        Board(
            [
                [
                    row("1", "A", {"Top-1": 80.0, "Error": 20.0}),
                    row("2", "B", {"Top-1": 85.0, "Error": 15.0}),
                    row("3", "C", {"Top-1": 70.0}),
                ]
            ],
            **{"Top-1": "higher", "Error": "lower"},
        ),
    )
    assert names(ops, f"{NET}/metrics") == ["error", "top-1"]
    assert read(ops, f"{NET}/metrics/top-1/ranking.json")["ids"] == ["2", "1", "3"]
    assert read(ops, f"{NET}/metrics/error/ranking.json")["ids"] == ["2", "1"]
    metric = read(ops, f"{NET}/metrics/error/metric.json")
    assert metric == {
        "name": "Error",
        "metric_id": None,
        "slug": "error",
        "direction": "lower",
        "direction_reported": "lower",
        "direction_source": "mcp_name_heuristic",
        "metric_note": None,
    }
    assert len(asked(world, "get_benchmark")) == 1


def test_a_multi_task_row_stays_unattributed_and_marks_the_board_partial(
    ops: Session, world: World
) -> None:
    merged = row("9", "Merged", {"Accuracy": 99.0}, tasks=["1", "2"])
    boards(world, Board([[row("1", "Mine", {"Accuracy": 80.0}), merged]]))
    assert names(ops, f"{NET}/unattributed") == ["9 - Merged"]
    result = read(ops, f"{NET}/unattributed/9 - Merged/result.json")
    assert result["evaluation"]["rank_scopes"][1]["task_id"] == "2"
    assert "unattributed" in result
    ranking = read(ops, f"{NET}/metrics/accuracy/ranking.json")
    assert ranking["ids"] == ["1"]
    assert ranking["ranks"] == {"1": 1}
    assert ranking["coverage"] == "partial"
    assert ranking["reasons"][-1]["keys"] == ["9"]


def test_lower_is_better_ties_share_a_rank_and_text_is_unranked(
    ops: Session, world: World
) -> None:
    rows = [
        row("13", "Five", {"Error": 5}),
        row("12", "Zero B", {"Error": 0}),
        row("11", "Zero A", {"Error": 0.0}),
        row("14", "Note", {"Error": "see appendix"}),
    ]
    boards(world, Board([rows], Error="lower"))
    board = f"{NET}/metrics/error"
    assert [n for n in names(ops, board) if n[0].isdigit()] == [
        "00000001 - 11 - Zero A",
        "00000001 - 12 - Zero B",
        "00000003 - 13 - Five",
    ]
    assert names(ops, f"{board}/unranked") == ["14 - Note"]
    result = read(ops, f"{board}/unranked/14 - Note/result.json")
    assert (result["score"], result["rank"]) == ("see appendix", None)
    assert "not a finite number" in result["unranked"]
    table = text(ops, f"{board}/leaderboard.md")
    assert "| 1 | Zero A | 0.0 |" in table
    assert "| 3 | Five | 5 |" in table
    assert "source: mcp_name_heuristic" in table


@pytest.mark.parametrize("direction", ["unknown", "conflicting"])
def test_a_metric_without_a_usable_direction_ranks_nothing(
    ops: Session, world: World, direction: str
) -> None:
    boards(world, Board([[row("1", "A", {"Accuracy": 1.0})]], Accuracy=direction))
    board = f"{NET}/metrics/accuracy"
    assert read(ops, f"{board}/ranking.json")["ids"] == []
    assert names(ops, f"{board}/unranked") == ["1 - A"]


def test_pages_that_disagree_on_a_direction_leave_it_unranked(
    ops: Session, world: World
) -> None:
    board = Board(
        [[row("1", "A", {"Accuracy": 1.0})], [row("2", "B", {"Accuracy": 2.0})]]
    )
    first = board.__call__

    def answer(args: dict[str, Any]) -> dict[str, Any] | httpx2.Response:
        found = first(args)
        if args["page"] == 2 and isinstance(found, dict):
            found["metric_directions"] = {"Accuracy": "lower"}
        return found

    world.catalog.answers["get_benchmark"] = answer
    ranking = read(ops, f"{NET}/metrics/accuracy/ranking.json")
    assert ranking["direction_reported"] == "conflicting"
    assert ranking["ids"] == []


def test_a_row_of_another_split_is_unranked_with_its_track(
    ops: Session, world: World
) -> None:
    rows = [
        row("1", "A", {"Accuracy": 80.0}),
        row("2", "B", {"Accuracy": 81.0}),
        row("3", "C", {"Accuracy": 99.0}, split="test-dev"),
    ]
    boards(world, Board([rows]))
    ranking = read(ops, f"{NET}/metrics/accuracy/ranking.json")
    assert ranking["ids"] == ["2", "1"]
    assert ranking["unranked"]["3"].startswith("another track: split='test-dev'")


def test_a_later_page_holds_the_best_score(ops: Session, world: World) -> None:
    pages = [[row(str(i), f"M{i}", {"Accuracy": 50.0 + i}) for i in range(25)]]
    pages.append([row("99", "Best", {"Accuracy": 99.0})])
    boards(world, Board(pages))
    board = f"{NET}/metrics/accuracy"
    first = sorted(n for n in names(ops, board) if n[0].isdigit())[0]
    assert first == "00000001 - 99 - Best"
    assert [a["page"] for a in asked(world, "get_benchmark")] == [1, 2]
    assert read(ops, f"{board}/ranking.json")["ranks_final"] is True


def test_a_failed_refresh_keeps_the_complete_board_stale(world: World) -> None:
    board = Board(
        [[row("1", "A", {"Accuracy": 80.0})], [row("2", "B", {"Accuracy": 90.0})]]
    )
    boards(world, board)
    path = f"{NET}/metrics/accuracy"
    ops = world.open()
    assert read(ops, f"{path}/ranking.json")["ids"] == ["2", "1"]
    board.pages[1] = [row("3", "C", {"Accuracy": 95.0})]
    board.down = {2}
    world.now += timedelta(days=1)
    ranking = read(ops, f"{path}/ranking.json")
    assert ranking["ids"] == ["2", "1"]
    assert ranking["coverage"] == "complete"
    assert ranking["stale"]["errno"] == errno.EIO
    assert "partial refresh" in ranking["stale"]["reason"]
    assert "00000001 - 2 - B" in names(ops, path)
    close(ops)
    board.down = set()
    again = world.open()
    assert read(again, f"{path}/ranking.json")["ids"] == ["3", "1"]
    close(again)


def test_a_first_partial_board_shows_evidence_without_ranks(
    ops: Session, world: World
) -> None:
    board = Board(
        [[row("1", "A", {"Accuracy": 80.0})], [row("2", "B", {"Accuracy": 90.0})]]
    )
    board.down = {2}
    boards(world, board)
    path = f"{NET}/metrics/accuracy"
    ranking = read(ops, f"{path}/ranking.json")
    assert (ranking["coverage"], ranking["ranks_final"]) == ("partial", False)
    assert ranking["ranks"] == {"1": None}
    assert ranking["reasons"][0]["page"] == 2
    assert ranking["reasons"][0]["tool"] == "get_benchmark"
    assert not [n for n in names(ops, path) if n[0].isdigit()]
    assert names(ops, f"{path}/unranked") == ["1 - A"]
    metadata = read(ops, f"{NET}/metadata.json")
    assert (metadata["coverage"], metadata["pages"]) == ("partial", 1)
    assert "observed" in metadata["metric_enumeration"]


def test_another_benchmark_on_page_one_is_an_error(ops: Session, world: World) -> None:
    board = Board([[row("1", "A", {"Accuracy": 80.0})]])
    board.key = "77"
    boards(world, board)
    assert errno_of(ops.readdir, f"{NET}/metrics", None) == errno.EIO


def test_a_result_links_its_paper_and_labels_its_code(
    ops: Session, world: World
) -> None:
    linked = row(
        "1",
        "Linked",
        {"Accuracy": 80.0},
        code_url=REPO,
        source_url="https://arxiv.org/pdf/1706.03762.pdf",
        hf_model_url="https://huggingface.co/t5-base",
    )
    bare = row("2", "Bare", {"Accuracy": 70.0}, paper_id="999")
    boards(world, Board([[linked, bare]]))
    result = f"{NET}/metrics/accuracy/00000001 - 1 - Linked"
    assert ops.readlink(f"{result}/paper") == f"{POINT}/paperswithcode.co/papers/755"
    code = text(ops, f"{result}/code.md")
    assert f"- <{REPO}>: paper-level repository of PwC paper 755 (official)" in code
    assert "also the reported code link of this result" in code
    assert "reported code link for this result; relation unspecified" not in code
    assert "- Score source: <https://arxiv.org/pdf/1706.03762.pdf>" in code
    assert "- Model card: <https://huggingface.co/t5-base>" in code
    other = f"{NET}/metrics/accuracy/00000002 - 2 - Bare"
    assert slurp(ops, f"{other}/code.md")[1] == 1
    bare_code = text(ops, f"{other}/code.md")
    assert "No code link is known for this result." in bare_code
    assert "unavailable" in bare_code
    assert read(ops, f"{other}/result.json")["score"] == 70.0
    table = text(ops, f"{NET}/metrics/accuracy/leaderboard.md")
    assert f"[code](<{REPO}>)" in table
    assert "code unknown" in table


def test_a_reported_code_link_unknown_to_the_paper_keeps_its_own_label(
    ops: Session, world: World
) -> None:
    url = "https://github.com/someone/run"
    boards(world, Board([[row("1", "A", {"Accuracy": 80.0}, code_url=url)]]))
    code = text(ops, f"{NET}/metrics/accuracy/00000001 - 1 - A/code.md")
    assert (
        f"- <{url}>: reported code link for this result; relation unspecified" in code
    )
    assert REPO in code


def test_two_metrics_and_an_alias_fetch_each_page_once(
    ops: Session, world: World
) -> None:
    pages = [
        [row("1", "A", {"Top-1": 80.0, "Top-5": 95.0})],
        [row("2", "B", {"Top-1": 81.0, "Top-5": 96.0})],
    ]
    boards(world, Board(pages, **{"Top-1": "higher", "Top-5": "higher"}))
    for metric in ("top-1", "top-5"):
        for name in ("ranking.json", "leaderboard.md"):
            slurp(ops, f"{NET}/metrics/{metric}/{name}")
    alias = "/paperswithcode.co/tasks/image-recognition"
    assert ops.readlink(alias) == f"{POINT}{TASK}"
    assert read(ops, f"{NET}/metrics/top-5/ranking.json")["ids"] == ["2", "1"]
    assert [a["page"] for a in asked(world, "get_benchmark")] == [1, 2]
    assert tools(world).count("list_benchmarks") == 1


def test_a_listing_with_a_malformed_dataset_skips_it(
    ops: Session, world: World
) -> None:
    world.catalog.answers["list_benchmarks"] = lambda _: {
        "items": [*DATASETS, {"id": "../1", "slug": "escape"}],
        "next_page": None,
    }
    assert names(ops, SETS) == ["imagenet", "imagenet-real"]


def test_identical_rows_merge_and_conflicting_versions_are_reported() -> None:
    a = row("1", "A", {"Accuracy": 1.0})
    found, conflicts = keyed([a, a, row("1", "A", {"Accuracy": 2.0})], "10")
    assert [r["key"] for r in found] == ["1"]
    assert conflicts == ["1"]


def test_rows_without_an_id_get_distinct_local_keys() -> None:
    a = row(None, "A", {"Accuracy": 1.0})
    b = row(None, "A", {"Accuracy": 2.0})
    found, conflicts = keyed([a, b, a], "10")
    keys = [r["key"] for r in found]
    assert len(keys) == 2
    assert all(k.startswith("local-") for k in keys)
    assert keys[1].startswith(keys[0] + "-")
    assert conflicts == []


def test_competition_ranks_skip_after_ties() -> None:
    assert competition([(5.0, "c"), (0.0, "b"), (0.0, "a")], "lower") == [
        (1, "a"),
        (1, "b"),
        (3, "c"),
    ]
    assert competition([(1.0, "a"), (2.0, "b")], "higher") == [(1, "b"), (2, "a")]


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0, 0.0),
        (90, 90.0),
        (0.9, 0.9),
        (True, None),
        ("85", None),
        (float("nan"), None),
    ],
)
def test_only_finite_numbers_are_scores(value: Any, expected: float | None) -> None:
    assert score(value) == expected


def test_metric_slugs_keep_each_name_distinct() -> None:
    found = metricslugs(["Top 1", "top-1", "%"])
    assert found["metric"] == "%"
    assert sorted(found.values()) == ["%", "Top 1", "top-1"]
    assert len(found) == 3


def test_colliding_dataset_slugs_take_their_ids() -> None:
    found = datasetnames(
        [{"id": "1", "slug": "a"}, {"id": "2", "slug": "a"}, {"id": "3", "slug": "B C"}]
    )
    assert sorted(found) == ["a~1", "a~2", "dataset~3"]


@pytest.mark.parametrize(("task", "dataset"), [("1", "../2"), ("x", "2")])
def test_a_board_path_takes_only_catalog_ids(
    tmp_path: Path, task: str, dataset: str
) -> None:
    with pytest.raises(ValueError, match="not a PwC leaderboard"):
        Places(tmp_path).board(task, dataset)


def test_two_versions_of_one_evaluation_make_the_board_partial(
    ops: Session, world: World
) -> None:
    pages = [[row("1", "A", {"Accuracy": 80.0})], [row("1", "A", {"Accuracy": 81.0})]]
    boards(world, Board(pages))
    ranking = read(ops, f"{NET}/metrics/accuracy/ranking.json")
    assert ranking["coverage"] == "partial"
    assert ranking["reasons"] == [
        {"reason": "two versions of one evaluation", "keys": ["1"]}
    ]
    assert ranking["ranks"] == {"1": None}


def test_a_next_page_that_does_not_advance_ends_the_traversal(
    ops: Session, world: World
) -> None:
    board = Board(
        [[row("1", "A", {"Accuracy": 80.0})], [row("2", "B", {"Accuracy": 81.0})]]
    )
    first = board.__call__

    def answer(args: dict[str, Any]) -> dict[str, Any] | httpx2.Response:
        found = first(args)
        if isinstance(found, dict):
            found["next_page"] = 1
        return found

    world.catalog.answers["get_benchmark"] = answer
    ranking = read(ops, f"{NET}/metrics/accuracy/ranking.json")
    assert ranking["reasons"][0]["reason"] == "cap or no progress"
    assert len(asked(world, "get_benchmark")) == 1


def test_a_result_without_a_catalog_paper_has_no_paper_link(
    ops: Session, world: World
) -> None:
    boards(world, Board([[row("1", "A", {"Accuracy": 80.0}, paper_id=None)]]))
    result = f"{NET}/metrics/accuracy/00000001 - 1 - A"
    assert sorted(names(ops, result)) == ["code.md", "result.json"]
    assert "Paper repositories: no PwC paper ID" in text(ops, f"{result}/code.md")
