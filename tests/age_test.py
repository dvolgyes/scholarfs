from pathlib import Path

import pytest

from scholarfs.net.shelf import Shelf
from scholarfs.net.shelves import shelves
from scholarfs.settings.cache import Cache

S2 = "https://api.semanticscholar.org"
LISTS = [
    ["GET", f"{S2}/graph/v1/paper/search?query=q&limit=10", None, False],
    ["GET", f"{S2}/graph/v1/paper/search/match?query=q", None, False],
    ["GET", f"{S2}/graph/v1/snippet/search?query=q", None, False],
    ["GET", f"{S2}/graph/v1/author/search?query=q", None, False],
    ["GET", f"{S2}/graph/v1/author/1741101/papers?limit=100", None, False],
    ["GET", f"{S2}/graph/v1/paper/{'a' * 40}/references?offset=0", None, False],
    ["GET", f"{S2}/graph/v1/paper/{'a' * 40}/citations?offset=0", None, False],
    ["GET", f"{S2}/recommendations/v1/papers/forpaper/{'a' * 40}", None, False],
    ["POST", f"{S2}/recommendations/v1/papers/", [1], False],
    ["pwc", "list_papers", {"task": "t"}],
    ["pwc", "list_tasks", {}],
    ["pwc", "get_benchmark", {"slug": "b"}],
    ["pwc", "get_paper_lineage", {"id": "755"}],
    ["pwc", "a_tool_added_later", {}],
]
DETAILS = [
    ["GET", f"{S2}/graph/v1/paper/{'a' * 40}?fields=title", None, False],
    ["GET", f"{S2}/graph/v1/paper/ARXIV:2001.00001", None, False],
    ["GET", f"{S2}/graph/v1/author/1741101", None, False],
    ["POST", f"{S2}/graph/v1/paper/batch", {"ids": ["x"]}, False],
    ["GET", "https://content.openalex.org/works/W1.pdf", None, True],
    ["pwc", "get_paper_info", {"id": "755"}],
    ["pwc", "read_paper", {"id": "755"}],
    ["pwc", "get_paper_evaluations", {"id": "755"}],
    ["pwc", "get_task", {"slug": "t"}],
    ["pwc", "get_method", {"slug": "m"}],
]


class Clock:
    def __init__(self) -> None:
        self.now = 1_000_000.0

    def __call__(self) -> float:
        return self.now


def kept(tmp_path: Path, parts: list[object], after: float) -> bool:
    clock = Clock()
    s2, pwc = shelves(tmp_path, Cache())
    shelf: Shelf = pwc if parts[0] == "pwc" else s2
    shelf.clock = clock
    shelf.put(parts, {"x": 1})
    clock.now += after
    return shelf.get(parts) is not None


@pytest.mark.parametrize("parts", LISTS)
def test_a_listing_answers_for_thirty_minutes(
    tmp_path: Path, parts: list[object]
) -> None:
    assert kept(tmp_path / "a", parts, 30 * 60 - 1)
    assert not kept(tmp_path / "b", parts, 30 * 60)


@pytest.mark.parametrize("parts", DETAILS)
def test_a_record_answers_for_one_day(tmp_path: Path, parts: list[object]) -> None:
    assert kept(tmp_path / "a", parts, 86400 - 1)
    assert not kept(tmp_path / "b", parts, 86400)
