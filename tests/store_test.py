import json
from pathlib import Path

import pytest

from scholarfs.store.keep import keep
from scholarfs.store.known import known
from scholarfs.store.layout import Layout
from scholarfs.store.save import save

A = "a" * 40
RECORD = {
    "paperId": A,
    "title": "A Paper",
    "abstract": "We study graphs.",
    "authors": [{"name": "Ada", "authorId": "1"}],
    "openAccessPdf": {"url": "", "status": None, "disclaimer": "notice"},
    "externalIds": {"DOI": "10.1/a"},
}


@pytest.fixture
def layout(tmp_path: Path) -> Layout:
    return Layout(tmp_path / "data")


def test_layout_refuses_ids_that_leave_the_store(layout: Layout) -> None:
    for bad in ("../" + A[3:], A.upper(), "x"):
        with pytest.raises(ValueError, match="not an S2 paper ID"):
            layout.file(bad, ".pdf")
    assert layout.file(A, "-abstract.md") == layout.papers / A / f"{A}-abstract.md"


def test_keep_merges_stubs_and_skips_bad_ids(layout: Layout) -> None:
    assert keep(layout, [RECORD, {"paperId": "../x"}, {"title": "no id"}]) == [A]
    keep(layout, [{"paperId": A, "title": "New Title"}])
    stub = known(layout, A)
    assert stub is not None
    assert (stub["title"], stub["abstract"]) == ("New Title", "We study graphs.")
    assert known(layout, "b" * 40) is None
    assert known(layout, "../etc") is None


def test_save_writes_snapshots_and_manifest(layout: Layout) -> None:
    written = save(layout, RECORD, at="2026-12-08T10:00:00Z")
    assert sorted(written) == sorted(
        [f"{A}-metadata.json", f"{A}.bib", f"{A}-abstract.md"]
    )
    meta = json.loads(layout.file(A, "-metadata.json").read_text())
    assert (meta["pdf_url"], meta["doi"], meta["venue"]) == (None, "10.1/a", None)
    assert meta["authors"] == [{"name": "Ada", "author_id": "1"}]
    assert (
        layout.file(A, "-abstract.md")
        .read_text()
        .startswith("# A Paper\n\nWe study graphs.")
    )
    manifest = json.loads(layout.file(A, "-manifest.json").read_text())
    bib = manifest["assets"][f"{A}.bib"]
    assert bib["size_bytes"] == layout.file(A, ".bib").stat().st_size
    assert bib["license"] is None
    assert (bib["origin"], bib["state"], bib["acquired_at"]) == (
        "semantic-scholar",
        "ok",
        "2026-12-08T10:00:00Z",
    )


def test_save_rewrites_only_changed_files_and_keeps_old_abstract(
    layout: Layout,
) -> None:
    save(layout, RECORD, at="2026-12-08T10:00:00Z")
    assert save(layout, RECORD, at="2026-12-09T10:00:00Z") == []
    changed = {**RECORD, "title": "Renamed", "abstract": None}
    assert sorted(save(layout, changed, at="2026-12-09T10:00:00Z")) == [
        f"{A}-metadata.json",
        f"{A}.bib",
    ]
    assert layout.file(A, "-abstract.md").exists()
    manifest = json.loads(layout.file(A, "-manifest.json").read_text())
    assert (
        manifest["assets"][f"{A}-abstract.md"]["acquired_at"] == "2026-12-08T10:00:00Z"
    )
