import json
import os
import stat as st
from collections.abc import Iterator
from errno import EBADF, EINVAL, EIO, EISDIR, ENOENT, ENOTDIR, EROFS
from pathlib import Path
from typing import Any

import httpx2
import pytest

from conftest import Fake
from scholarfs._vendor.mfusepy import FuseOSError
from scholarfs.fs.guard import Guard
from scholarfs.fs.journal import Journal
from scholarfs.fs.reader import Reader
from scholarfs.nodes.assemble import assemble
from scholarfs.settings.model import Settings
from scholarfs.state.change import Action, Change
from scholarfs.state.store import Store
from scholarfs.store.layout import Layout
from scholarfs.store.save import save

A = "a" * 40
B = "b" * 40
C = "c" * 40
POINT = "/mnt/view"
OUTCOMES = ["status.json", "results.json", "results.tsv"]
RECORD = {
    "paperId": A,
    "title": "Graph retrieval",
    "year": 2020,
    "abstract": "We retrieve graphs.",
    "authors": [{"authorId": "1", "name": "Ada Lovelace"}],
    "externalIds": {"DOI": "10.1000/a"},
    "citationCount": 3,
}

SNIPPETS = [
    {
        "snippet": {"text": "graphs help", "section": "Intro"},
        "score": 0.9,
        "paper": {"corpusId": 1},
    },
    {
        "snippet": {"text": "odd"},
        "score": 0.5,
        "paper": {"corpusId": 2, "title": "Odd"},
    },
]


class Wire:
    """A fake S2 that answers searches and batch lookups and counts requests."""

    def __init__(self) -> None:
        self.paths: list[str] = []
        self.rows: dict[str, dict[str, Any]] = {
            "DOI:10.1000/a": RECORD,
            "CorpusId:1": RECORD,
            "CorpusId:2": {"paperId": "../../etc", "title": "Odd"},
        }

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.paths.append(request.url.path)
        if request.url.path == "/graph/v1/paper/batch":
            ids = json.loads(request.content)["ids"]
            return httpx2.Response(200, json=[self.rows.get(i) for i in ids])
        if request.url.path == "/graph/v1/paper/search":
            return httpx2.Response(
                200, json={"total": 1, "offset": 0, "data": [RECORD]}
            )
        if request.url.path == "/graph/v1/author/search":
            rows = [
                {"authorId": "7", "name": "Ada"},
                {"authorId": "../x", "name": "Bad"},
            ]
            return httpx2.Response(200, json={"total": 2, "offset": 0, "data": rows})
        if request.url.path == "/graph/v1/snippet/search":
            return httpx2.Response(200, json={"data": SNIPPETS})
        return httpx2.Response(404, json={"error": "not found"})


@pytest.fixture
def wire() -> Wire:
    return Wire()


@pytest.fixture
def ops(tmp_path: Path, fake: Fake, wire: Wire) -> Iterator[Reader]:
    store = Store(tmp_path / "data")
    mount = assemble(store, fake(wire), Settings(), point=Path(POINT))
    yield Reader(mount, owner=(1000, 1000), mtime=1)
    store.close()


def slurp(ops: Reader, path: str) -> tuple[bytes, int]:
    fh = ops.open(path, os.O_RDONLY)
    data = ops.read(path, 1 << 20, 0, fh)
    direct = ops.direct(fh)
    ops.release(path, fh)
    return data, int(direct)


def attrs(ops: Reader, path: str) -> dict[str, int]:
    return ops.getattr(path, None)


def names(ops: Reader, path: str) -> list[str]:
    return [name for name, _, _ in ops.readdir(path, None)][2:]


def errno_of(call: Any, *args: Any) -> int:
    with pytest.raises(FuseOSError) as err:
        call(*args)
    assert err.value.errno is not None
    return err.value.errno


def label(
    ops: Reader, paper: str, value: str = "positive", name: str = "retrieval"
) -> None:
    store = ops.mount.store
    changes = [] if name in store.state.collections else [Change(Action.CREATE, name)]
    changes.append(Change(Action.CLASSIFY, name, paper, None, value))
    store.transact(changes)


def stub(ops: Reader, record: dict[str, Any]) -> None:
    path = ops.mount.layout.stub(record["paperId"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record))


def test_root_lists_the_layout_and_hides_canonical_trees(ops: Reader) -> None:
    assert names(ops, "/") == [
        "llms.txt",
        ".paperfs",
        "papers",
        "paperid",
        "authors",
        "collections",
        "search",
        "search-title",
        "search-author",
        "search-snippet",
    ]
    assert (
        names(ops, "/papers") == names(ops, "/paperid") == names(ops, "/authors") == []
    )
    text, _ = slurp(ops, "/llms.txt")
    assert b"paperid/<ref>" in text
    assert b'"bibtex_max_bytes"' in text


def test_collection_shows_its_views_and_entries(ops: Reader) -> None:
    stub(ops, RECORD)
    label(ops, A)
    assert names(ops, "/collections") == [
        "retrieval",
        "retrieval-recommendation",
        "retrieval-negative-sample",
        "retrieval-hidden",
        "retrieval.bibtex",
        "retrieval-recommendation.json",
    ]
    assert names(ops, "/collections/retrieval") == [f"{A} - Graph retrieval"]
    assert names(ops, "/collections/retrieval-hidden") == []
    assert attrs(ops, f"/collections/retrieval/{A}")["st_mode"] == st.S_IFDIR | 0o755
    assert (
        attrs(ops, f"/collections/retrieval/{A} - Old title")["st_mode"]
        == st.S_IFDIR | 0o755
    )
    assert errno_of(ops.getattr, f"/collections/retrieval-hidden/{A}", None) == ENOENT
    bib, _ = slurp(ops, "/collections/retrieval.bibtex")
    assert bib.startswith(f"@article{{{A},".encode()) or bib.startswith(
        f"@misc{{{A},".encode()
    )


def test_entry_and_canonical_directories_share_files(ops: Reader) -> None:
    stub(ops, RECORD)
    label(ops, A)
    entry = f"/collections/retrieval/{A} - Graph retrieval"
    inside = names(ops, entry)
    assert {f"{A}-metadata.json", f"{A}.bib", f"{A}-abstract.md", "attachments"} <= set(
        inside
    )
    assert ops.readlink(f"{entry}/references") == f"{POINT}/papers/{A}/references"
    canonical = attrs(ops, f"/papers/{A}/references")
    assert canonical["st_mode"] == st.S_IFDIR | 0o555
    alias = attrs(ops, f"{entry}/{A}.bib")
    home = attrs(ops, f"/papers/{A}/{A}.bib")
    assert alias["st_ino"] == home["st_ino"]
    assert alias["st_nlink"] == 2
    assert alias["st_mode"] == st.S_IFREG | 0o444
    assert attrs(ops, entry)["st_ino"] != attrs(ops, f"/papers/{A}")["st_ino"]


def test_stand_ins_match_the_saved_snapshots(ops: Reader) -> None:
    stub(ops, RECORD)
    layout: Layout = ops.mount.layout
    before, _ = slurp(ops, f"/papers/{A}/{A}-metadata.json")
    save(layout, RECORD, at="2026-01-01T00:00:00Z")
    after, _ = slurp(ops, f"/papers/{A}/{A}-metadata.json")
    assert before == after == layout.file(A, "-metadata.json").read_bytes()
    assert f"{A}-manifest.json" in names(ops, f"/papers/{A}")


def test_reader_files_are_writable_and_managed_ones_are_not(ops: Reader) -> None:
    stub(ops, RECORD)
    folder = ops.mount.layout.papers / A
    (folder / "attachments" / "figs").mkdir(parents=True)
    (folder / "attachments" / "notes.md").write_text("mine")
    (folder / "attachments" / "figs" / "a.png").write_bytes(b"png")
    (folder / "attachments" / "loop").symlink_to(folder)
    (folder / f"{A}-content.md").write_text("# text")
    (folder / f"{A}-references.bib").write_text("")
    assert attrs(ops, f"/papers/{A}/{A}-content.md")["st_mode"] == st.S_IFREG | 0o644
    assert (
        attrs(ops, f"/papers/{A}/{A}-references.bib")["st_mode"] == st.S_IFREG | 0o444
    )
    assert (
        attrs(ops, f"/papers/{A}/attachments/notes.md")["st_mode"] == st.S_IFREG | 0o644
    )
    assert slurp(ops, f"/papers/{A}/attachments/notes.md") == (b"mine", 0)
    assert names(ops, f"/papers/{A}/attachments") == ["figs", "notes.md"]
    assert slurp(ops, f"/papers/{A}/attachments/figs/a.png") == (b"png", 0)


def test_papers_resolves_only_known_ids_without_requests(
    ops: Reader, wire: Wire
) -> None:
    assert errno_of(ops.getattr, f"/papers/{A}", None) == ENOENT
    assert errno_of(ops.getattr, "/papers/not-an-id", None) == ENOENT
    stub(ops, RECORD)
    ops.mount.store.transact([Change(Action.ALIAS, paper=B, new=A)])
    assert attrs(ops, f"/papers/{A}")["st_mode"] == st.S_IFDIR | 0o755
    assert ops.readlink(f"/papers/{B}") == f"{POINT}/papers/{A}"
    assert wire.paths == []


def test_paperid_resolves_once_and_remembers(ops: Reader, wire: Wire) -> None:
    assert ops.readlink("/paperid/DOI:10.1000%2Fa") == f"{POINT}/papers/{A}"
    assert ops.readlink("/paperid/doi:10.1000%2Fa") == f"{POINT}/papers/{A}"
    assert ops.readlink(f"/paperid/{A}") == f"{POINT}/papers/{A}"
    assert wire.paths == ["/graph/v1/paper/batch"]
    assert errno_of(ops.getattr, "/paperid/nonsense", None) == ENOENT
    assert errno_of(ops.getattr, "/paperid/DOI:10.1000%2Fmissing", None) == ENOENT
    assert len(wire.paths) == 2


def test_paperid_records_an_alias_for_a_merged_id(ops: Reader, wire: Wire) -> None:
    wire.rows[C] = RECORD
    assert ops.readlink(f"/paperid/{C}") == f"{POINT}/papers/{A}"
    assert ops.mount.store.state.aliases == {C: A}
    assert ops.readlink(f"/papers/{C}") == f"{POINT}/papers/{A}"


def test_query_runs_once_at_first_listing(ops: Reader, wire: Wire) -> None:
    query = "/search/graph retrieval&limit=5"
    assert attrs(ops, query)["st_mode"] == st.S_IFDIR | 0o755
    status, _ = slurp(ops, f"{query}/status.json")
    assert json.loads(status)["state"] == "pending"
    assert errno_of(ops.getattr, f"{query}/.git", None) == ENOENT
    assert wire.paths == []
    assert names(ops, query) == [*OUTCOMES, f"{A} - Graph retrieval"]
    names(ops, query)
    assert wire.paths == ["/graph/v1/paper/search"]
    tsv, _ = slurp(ops, f"{query}/results.tsv")
    assert tsv.splitlines()[1] == f"1\t{A}\t2020\t3\tGraph retrieval".encode()
    assert names(ops, "/search") == ["graph retrieval&limit=5"]
    assert attrs(ops, f"/papers/{A}")["st_mode"] == st.S_IFDIR | 0o755


def test_author_search_links_to_author_directories(ops: Reader) -> None:
    assert names(ops, "/search-author/ada") == [*OUTCOMES, "7 - Ada"]
    assert ops.readlink("/search-author/ada/7") == f"{POINT}/authors/7"
    assert ops.readlink("/search-author/ada/7 - Anything") == f"{POINT}/authors/7"
    assert errno_of(ops.getattr, "/search-author/ada/7x", None) == ENOENT


def test_snippet_search_writes_notes(ops: Reader) -> None:
    assert names(ops, "/search-snippet/graphs") == [*OUTCOMES, "0001.md", "0002.md"]
    first, _ = slurp(ops, "/search-snippet/graphs/0001.md")
    assert b"graphs help" in first
    assert f"{POINT}/papers/{A}".encode() in first
    second, _ = slurp(ops, "/search-snippet/graphs/0002.md")
    assert b"etc" not in second


def test_reading_results_of_a_pending_query_runs_it(ops: Reader, wire: Wire) -> None:
    assert attrs(ops, "/search/q/results.json")["st_size"] == 0
    data, direct = slurp(ops, "/search/q/results.json")
    assert json.loads(data)["count"] == 1
    assert direct == 1
    assert wire.paths == ["/graph/v1/paper/search"]


def test_malformed_query_is_absent_and_logged(ops: Reader, wire: Wire) -> None:
    assert errno_of(ops.getattr, "/search/q&limit=0", None) == ENOENT
    log, direct = slurp(ops, "/.paperfs/log.jsonl")
    row = json.loads(log.splitlines()[-1])
    assert row["errno"] == "ENOENT"
    assert row["path"] == "/search/q&limit=0"
    assert direct == 1
    assert wire.paths == []


def test_control_files(ops: Reader) -> None:
    config, _ = slurp(ops, "/.paperfs/config.json")
    assert json.loads(config)["pdf_fetch"] == "open"
    jobs, _ = slurp(ops, "/.paperfs/jobs.json")
    assert json.loads(jobs) == {"pending": [], "running": [], "failed": []}
    stats, _ = slurp(ops, "/.paperfs/stats.json")
    assert "api.semanticscholar.org" in json.loads(stats)["hosts"]


def test_callback_errors(ops: Reader) -> None:
    stub(ops, RECORD)
    assert errno_of(ops.open, "/llms.txt", os.O_WRONLY) == EROFS
    assert errno_of(ops.open, "/collections", os.O_RDONLY) == EISDIR
    assert errno_of(ops.readlink, "/llms.txt") == EINVAL
    assert errno_of(ops.readdir, "/llms.txt", None) == ENOTDIR
    assert errno_of(ops.getattr, "/llms.txt/x", None) == ENOTDIR
    assert errno_of(ops.read, None, 1, 0, 99) == EBADF
    assert errno_of(ops.getattr, "/nowhere", None) == ENOENT
    assert ops.statfs("/")["f_namemax"] > 0


def test_guard_turns_unexpected_errors_into_eio() -> None:
    journal = Journal()
    with pytest.raises(FuseOSError) as err, Guard(journal, "/x"):
        raise KeyError("boom")
    assert err.value.errno == EIO
    assert b"internal error: KeyError" in journal.text()


def test_journal_scrubs_url_secrets() -> None:
    journal = Journal()
    url = "https://user:pw@host/x?token=abc#f"  # pragma: allowlist secret
    journal.add("/p", ENOENT, f"GET {url} failed")
    row = json.loads(journal.text())
    assert row["message"] == "GET https://host/x?token= failed"
