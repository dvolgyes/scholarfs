import json
from errno import EINVAL

import httpx2
import pytest

from conftest import Fake
from scholarfs.bib.bibliography import bibliography
from scholarfs.bib.claim import Claim
from scholarfs.bib.escape import escape
from scholarfs.bib.parse import parse
from scholarfs.bib.render import render
from scholarfs.bib.resolve import resolve
from scholarfs.errors import FsError

A = "a" * 40
B = "b" * 40
RECORD = {
    "paperId": A,
    "title": "Graphs {and} 100% Recall & More",
    "authors": [{"name": "Ada Lovelace", "authorId": "1"}, {"name": "Alan Turing"}],
    "year": 2020,
    "journal": {"name": "J. Graphs"},
    "externalIds": {"DOI": "10.1000/xyz", "ArXiv": "2001.00001v2"},
}


def test_parse_reads_entries_values_and_comments() -> None:
    text = """
    Some notes with no entry marker.
    @comment{ignored {nested} }
    @string{jg = "J. Graphs"}
    @Article{key1,
      Title = {An {illustrative}
               paper},
      journal = jg # " extra",
      year = 2020,
      title = {second title is ignored},
    }
    @misc(key2, note = "a {quoted} value")
    @misc{aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa}
    """
    items = parse(text)
    assert [(i.kind, i.key) for i in items] == [
        ("article", "key1"),
        ("misc", "key2"),
        ("misc", A),
    ]
    assert items[0].fields == {
        "title": "An {illustrative} paper",
        "journal": "jg extra",
        "year": "2020",
    }
    assert items[1].fields["note"] == "a {quoted} value"


@pytest.mark.parametrize(
    "text",
    [
        "",
        "no entries here",
        "@article{key, title = {unclosed}",
        "@article{key title = {a}}",
        "@article{, title = {a}}",
        "@article{key, title {a}}",
        "@article{key, title = {a}} @misc{",
        "@comment{" + "{" * 100_000,
    ],
)
def test_parse_refuses_malformed_text(text: str) -> None:
    with pytest.raises(FsError) as err:
        parse(text)
    assert err.value.code == EINVAL


def test_deep_nesting_costs_no_recursion() -> None:
    depth = 200_000
    item = parse("@misc{k, note = {" + "{" * depth + "}" * depth + "}}")[0]
    assert len(item.fields["note"]) == 2 * depth


def test_escape_balances_braces_and_escapes_specials() -> None:
    assert escape("a {b}  c\n d") == "a {b} c d"
    assert escape("a } b {") == "a  b "
    assert escape("50% & #1 \\& ok") == "50\\% \\& \\#1 \\& ok"


def test_render_round_trips_identity() -> None:
    text = render(RECORD)
    assert text.startswith(f"@article{{{A},\n")
    item = parse(text)[0]
    assert item.key == A
    assert item.fields["author"] == "Ada Lovelace and Alan Turing"
    assert item.fields["title"] == "Graphs {and} 100\\% Recall \\& More"
    assert item.fields["eprint"] == "2001.00001"
    assert Claim.of(item).refs == {A, "DOI:10.1000/xyz", "ARXIV:2001.00001"}
    assert parse(render({"paperId": B}))[0].kind == "misc"


def test_bibliography_sorts_and_stubs_pending_papers() -> None:
    text = bibliography([B, A, B], lambda key: RECORD if key == A else None)
    assert [(i.key, i.kind) for i in parse(text)] == [(A, "article"), (B, "misc")]
    assert parse(text)[1].fields == {"s2paperid": B}
    assert bibliography([], lambda key: None) == ""


@pytest.mark.parametrize(
    ("entry", "refs", "problem"),
    [
        (f"@misc{{{A}}}", {A}, None),
        (f"@misc{{k, s2paperid = {{{A.upper()}}}}}", {A}, None),
        ("@misc{k, doi = {https://doi.org/10.1000/A}}", {"DOI:10.1000/A"}, None),
        (
            "@misc{k, eprint = {2001.00001v3}, archivePrefix = {arXiv}}",
            {"ARXIV:2001.00001"},
            None,
        ),
        ("@misc{k, eprint = {123}, archiveprefix = {PubMed}}", set(), "no identifier"),
        ("@misc{k, title = {only a title}}", set(), "no identifier"),
        ("@misc{k, doi = {nonsense}}", set(), "malformed doi"),
        (
            "@misc{k, s2paperid = {xyz}, eprint = {bad}}",
            set(),
            "malformed eprint, s2paperid",
        ),
    ],
)
def test_claims(entry: str, refs: set[str], problem: str | None) -> None:
    claim = Claim.of(parse(entry)[0])
    assert (claim.refs, claim.problem) == (refs, problem)


def batch(request: httpx2.Request) -> httpx2.Response:
    ids = json.loads(request.content)["ids"]
    known = {"DOI:10.1000/a": A, "ARXIV:2001.00001": A, "DOI:10.1000/b": B}
    return httpx2.Response(
        200, json=[{"paperId": known[i]} if i in known else None for i in ids]
    )


def test_resolve_uses_one_batch_and_deduplicates(fake: Fake) -> None:
    calls: list[list[str]] = []

    def count(request: httpx2.Request) -> httpx2.Response:
        calls.append(json.loads(request.content)["ids"])
        return batch(request)

    text = f"@misc{{x, doi = {{10.1000/a}}, eprint = {{2001.00001}}}} @misc{{{A}}} @misc{{y, doi = {{10.1000/b}}}}"
    claims = [Claim.of(i) for i in parse(text)]
    verdict = resolve(fake(count), claims, lambda key: key)
    assert verdict.ids == (A, B)
    assert verdict.problems == ()
    assert calls == [["ARXIV:2001.00001", "DOI:10.1000/a", "DOI:10.1000/b"]]


def test_resolve_reports_conflicts_and_unknowns(fake: Fake) -> None:
    text = (
        "@misc{x, doi = {10.1000/a}, s2paperid = {"
        + B
        + "}} @misc{y, doi = {10.1000/none}} @misc{z, title = {t}}"
    )
    verdict = resolve(fake(batch), [Claim.of(i) for i in parse(text)], lambda key: key)
    assert verdict.ids == ()
    assert verdict.problems == (
        "x: identifiers name different papers",
        "y: unknown to S2: DOI:10.1000/none",
        "z: no identifier",
    )


def test_resolve_follows_aliases_without_a_request(fake: Fake) -> None:
    def never(request: httpx2.Request) -> httpx2.Response:
        raise AssertionError("no request expected")

    verdict = resolve(
        fake(never),
        [Claim.of(parse(f"@misc{{{B}}}")[0])],
        lambda key: {B: A}.get(key, key),
    )
    assert verdict.ids == (A,)
