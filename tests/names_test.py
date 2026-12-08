import pytest

from scholarfs.names.collection import problem
from scholarfs.names.entry import NAME_BYTES, TITLE_CHARS, entry
from scholarfs.names.key import key
from scholarfs.names.scratch import scratch

ID = "0123456789abcdef0123456789abcdef01234567"


def test_entry_cleans_and_cuts_title() -> None:
    name = entry(ID, "  A/B\ttest\n" + "x" * 100)
    assert name.startswith(f"{ID} - A B test ")
    assert len(name) == len(ID) + 3 + TITLE_CHARS


@pytest.mark.parametrize("title", [None, "", " \x00 "])
def test_entry_untitled_for_blank_title(title: str | None) -> None:
    assert entry(ID, title) == f"{ID} - Untitled"


def test_entry_keeps_combining_sequence_whole() -> None:
    shown = entry(ID, "a" * 59 + "é́" + "z").split(" - ", 1)[1]
    assert shown == "a" * 59


def test_entry_is_nfc() -> None:
    assert entry(ID, "é") == f"{ID} - é"


def test_entry_fits_255_bytes_for_wide_characters() -> None:
    name = entry("k" * 150, "\U0001f600" * 60)
    assert len(name.encode()) <= NAME_BYTES
    assert name.startswith("k" * 150 + " - \U0001f600")


@pytest.mark.parametrize(
    ("name", "found"),
    [
        (ID, ID),
        (f"{ID} - any title - with dashes", ID),
        (f"{ID} -no", None),
        (f"{ID}x", None),
        (ID.upper(), None),
        ("ARXIV:1706.03762", None),
    ],
)
def test_key_reads_only_the_id(name: str, found: str | None) -> None:
    assert key(name) == found


@pytest.mark.parametrize(
    "bad",
    [
        "",
        " ",
        "a/b",
        ".dot",
        "@at",
        "x-hidden",
        "x-recommendation",
        "x.bibtex",
        "a\tb",
        "y" * 240,
    ],
)
def test_problem_refuses(bad: str) -> None:
    assert problem(bad) is not None


def test_problem_accepts() -> None:
    assert problem("graph search") is None


@pytest.mark.parametrize(
    ("name", "hit"),
    [
        (".x.swp", True),
        ("a~", True),
        ("4913", True),
        (".#a", True),
        ("#a#", True),
        ("a.bib", False),
    ],
)
def test_scratch(name: str, hit: bool) -> None:
    assert scratch(name) is hit
