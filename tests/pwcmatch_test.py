import errno
from pathlib import Path
from typing import Any

import pytest

from conftest import Catalog, mcp, recorded
from scholarfs.errors import FsError
from scholarfs.pwc.claim import claim
from scholarfs.pwc.failure import PwcError
from scholarfs.pwc.matches import Matches
from scholarfs.pwc.pages import pages
from scholarfs.pwc.places import Places
from scholarfs.pwc.rendition import rendition
from scholarfs.pwc.saved import saved

T = "204e3073870fae3d05bcbc2f6a8e263d9b72e776"  # pragma: allowlist secret
U = "1" * 40
AT = "2026-12-08T10:00:00Z"
IDS = {"ArXiv": "1706.03762"}


class Lookup:
    """Answers a PwC lookup by arXiv ID and counts the calls."""

    def __init__(self, answer: dict[str, Any] | FsError) -> None:
        self.answer = answer
        self.asked: list[str] = []

    def __call__(self, base: str) -> dict[str, Any]:
        self.asked.append(base)
        if isinstance(self.answer, FsError):
            raise self.answer
        return self.answer


@pytest.fixture
def matches(tmp_path: Path) -> Matches:
    return Matches(tmp_path / "matches.json")


def test_a_match_is_saved_and_answers_again_without_a_lookup(matches: Matches) -> None:
    lookup = Lookup(recorded("paper"))
    row = claim(matches, T, IDS, lookup, at=AT)
    assert (row["state"], row["pwc"], row["s2"]) == ("matched", "755", T)
    assert claim(matches, T, IDS, lookup, at=AT) == row
    assert lookup.asked == ["1706.03762"]
    assert matches.pwc("755") == row


def test_an_s2_paper_without_an_arxiv_id_sends_no_lookup(matches: Matches) -> None:
    lookup = Lookup(recorded("paper"))
    assert claim(matches, T, {"DOI": "10.1/x"}, lookup, at=AT)["state"] == "no_match"
    assert lookup.asked == []


def test_a_record_that_the_catalog_lacks_is_no_match(matches: Matches) -> None:
    lookup = Lookup(FsError(errno.ENOENT, "not_found: 1706.03762"))
    row = claim(matches, T, IDS, lookup, at=AT)
    assert (row["state"], row["pwc"]) == ("no_match", None)


def test_public_metadata_outside_the_catalog_is_no_match(matches: Matches) -> None:
    lookup = Lookup(recorded("paper") | {"in_catalog": False})
    assert claim(matches, T, IDS, lookup, at=AT)["state"] == "no_match"


def test_a_failed_lookup_stays_pending_and_is_tried_again(matches: Matches) -> None:
    lookup = Lookup(FsError(errno.EIO, "down"))
    with pytest.raises(FsError):
        claim(matches, T, IDS, lookup, at=AT)
    row = matches.s2(T)
    assert row is not None
    assert row["state"] == "pending"
    lookup.answer = recorded("paper")
    assert claim(matches, T, IDS, lookup, at=AT)["state"] == "matched"
    assert len(lookup.asked) == 2
    assert len(matches.rows()) == 1


def test_another_arxiv_id_is_a_conflict_that_keeps_the_pwc_row(
    matches: Matches,
) -> None:
    held = matches.put({"pwc": "755", "s2": None, "state": "pending"})
    other = recorded("paper")
    other["paper"] = other["paper"] | {"arxiv_id": "1801.00001"}
    row = claim(matches, T, IDS, Lookup(other), at=AT)
    assert (row["state"], row["pwc"], row["candidate"]) == ("conflict", None, "755")
    assert matches.pwc("755") == held


def test_a_record_matched_to_another_s2_paper_is_a_conflict(matches: Matches) -> None:
    rival = matches.put({"pwc": "755", "s2": U, "state": "matched"})
    row = claim(matches, T, IDS, Lookup(recorded("paper")), at=AT)
    assert (row["state"], row["candidate"]) == ("conflict", "755")
    assert matches.pwc("755") == rival
    assert matches.s2(U) == rival


def test_a_record_with_a_malformed_catalog_id_is_no_match(matches: Matches) -> None:
    odd = recorded("paper")
    odd["paper"] = odd["paper"] | {"id": "../755"}
    assert claim(matches, T, IDS, Lookup(odd), at=AT)["state"] == "no_match"


def answers(found: dict[Any, Any]) -> Catalog:
    catalog = Catalog()
    catalog.answers["read_paper"] = lambda args: found[args.get("cursor")]
    catalog.answers["get_paper_evaluations"] = lambda args: found[args["page"]]
    return catalog


def test_a_rendition_follows_its_cursor() -> None:
    catalog = answers(
        {
            None: {
                "paper": "755",
                "markdown": "a",
                "truncated": True,
                "next_cursor": "c",
            },
            "c": {
                "paper": "755",
                "markdown": "b",
                "truncated": False,
                "next_cursor": None,
            },
        }
    )
    assert rendition(mcp(catalog), "755") == "ab"
    assert catalog.calls[1] == ("read_paper", {"paper": "755", "cursor": "c"})


@pytest.mark.parametrize(
    "second",
    [
        {"paper": "999", "markdown": "b", "truncated": False},
        {"paper": "755", "markdown": None, "truncated": False},
    ],
)
def test_a_chunk_of_another_paper_or_without_text_fails(second: dict[str, Any]) -> None:
    first = {"paper": "755", "markdown": "a", "truncated": True, "next_cursor": "c"}
    with pytest.raises(PwcError) as caught:
        rendition(mcp(answers({None: first, "c": second})), "755")
    assert caught.value.code == errno.EIO


def test_a_truncated_chunk_without_a_cursor_is_not_returned() -> None:
    cut = {"paper": "755", "markdown": "a", "truncated": True, "next_cursor": None}
    with pytest.raises(PwcError) as caught:
        rendition(mcp(answers({None: cut})), "755")
    assert caught.value.code == errno.EIO


def test_pages_follow_next_page_until_the_last() -> None:
    catalog = answers(
        {
            1: {"evaluations": [1, 2], "next_page": 2, "evaluation_count": 3},
            2: {"evaluations": [3], "next_page": None},
        }
    )
    found = pages(
        mcp(catalog), "get_paper_evaluations", {"paper": "755"}, "evaluations"
    )
    assert found == {
        "rows": [1, 2, 3],
        "coverage": "complete",
        "pages": 2,
        "reported": 3,
    }
    assert [args["limit"] for _, args in catalog.calls] == [25, 25]


@pytest.mark.parametrize(("cap", "count"), [(2, 2), (100, 3)])
def test_a_capped_or_looping_list_is_partial(cap: int, count: int) -> None:
    catalog = answers(
        {
            1: {"evaluations": [1], "next_page": 2},
            2: {"evaluations": [2], "next_page": 3},
            3: {"evaluations": [3], "next_page": 1},
        }
    )
    found = pages(mcp(catalog), "get_paper_evaluations", {}, "evaluations", cap=cap)
    assert (found["coverage"], found["pages"]) == ("partial", count)


@pytest.mark.parametrize("key", ["../1", "", "1a", "1" * 13])
def test_a_cache_path_takes_only_catalog_ids(tmp_path: Path, key: str) -> None:
    with pytest.raises(ValueError, match="not a PwC catalog ID"):
        Places(tmp_path).paper(key)


@pytest.mark.parametrize("data", [b"{not json", b'{"fetched": 1, "data": {}}', b"[]"])
def test_a_damaged_snapshot_reads_as_absent(tmp_path: Path, data: bytes) -> None:
    path = tmp_path / "record.json"
    path.write_bytes(data)
    assert saved(path) is None


@pytest.mark.parametrize(
    "where",
    [
        lambda p: p.entity("papers", "transformer"),
        lambda p: p.entity("tasks", "../x"),
        lambda p: p.index("papers"),
        lambda p: p.feed("tasks", None, "hot", 1),
        lambda p: p.feed("tasks", "../x", "newest", 1),
        lambda p: p.feed("tasks", None, "newest", 0),
    ],
)
def test_a_taxonomy_cache_path_takes_only_known_parts(
    tmp_path: Path, where: Any
) -> None:
    with pytest.raises(ValueError, match="not a PwC"):
        where(Places(tmp_path))
