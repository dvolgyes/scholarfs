import hashlib
import json
import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from conftest import Fake
from fs_test import POINT, RECORD, A, Wire, label, slurp
from scholarfs.adopt.library import library
from scholarfs.adopt.media import SNAPSHOTS
from scholarfs.disk.replace import replace
from scholarfs.fs.session import Session
from scholarfs.jobs.wanted import wanted
from scholarfs.nodes.assemble import assemble
from scholarfs.settings.model import Settings
from scholarfs.state.store import Store
from scholarfs.store.asset import Asset
from scholarfs.store.keep import keep
from scholarfs.store.note import note
from scholarfs.store.save import SOURCE, save
from scholarfs.store.version import version

B = "b" * 40
AT = "2026-12-01T09:00:00Z"
NOW = datetime(2026, 12, 8, 10, 0, tzinfo=UTC)
PDF = b"%PDF-1.7\n" + b"u" * 2000 + b"\n%%EOF\n"
MINE = b"%PDF-1.7\n" + b"m" * 1000 + b"\n%%EOF\n"


@pytest.fixture
def wire() -> Wire:
    return Wire()


@pytest.fixture
def ops(tmp_path: Path, fake: Fake, wire: Wire) -> Iterator[Session]:
    store = Store(tmp_path / "data", clock=lambda: NOW)
    mount = assemble(store, fake(wire), Settings(), point=Path(POINT))
    found = Session(mount, owner=(1000, 1000), mtime=1, invalidate=lambda _: None)
    for key in (A, B):
        stored(found, RECORD | {"paperId": key})
        label(found, key)
    yield found
    mount.background.jobs.stop()
    mount.pdfs.close()
    store.close()


def stored(ops: Session, record: dict[str, Any]) -> None:
    """Save the snapshots and an upstream PDF of ``record``, as the jobs do."""
    layout, key = ops.mount.layout, record["paperId"]
    keep(layout, [record])
    save(layout, record, at=AT)
    replace(layout.file(key, ".pdf"), PDF)
    asset = Asset(
        "semantic-scholar", "https://example.org/a.pdf", AT, "application/pdf"
    )
    note(layout, key, f"{key}.pdf", asset.record(PDF))


def assets(ops: Session, key: str = A) -> dict[str, dict[str, Any]]:
    index = ops.mount.layout.file(key, "-manifest.json")
    found: dict[str, dict[str, Any]] = json.loads(index.read_bytes())["assets"]
    return found


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def test_size_and_time_decide_which_files_are_read(ops: Session) -> None:
    layout = ops.mount.layout
    bib, pdf = layout.file(A, ".bib"), layout.file(A, ".pdf")
    before = assets(ops)
    info = bib.stat()
    bib.write_bytes(b"x" * info.st_size)
    os.utime(bib, ns=(info.st_atime_ns, info.st_mtime_ns))
    os.utime(pdf, ns=(1, 1))
    library(ops.mount)
    after = assets(ops)
    assert bib.read_bytes() == b"x" * info.st_size
    assert after[pdf.name] == before[pdf.name] | {"mtime_ns": 1}
    assert after | {pdf.name: before[pdf.name]} == before
    assert not (layout.papers / A / "versions").exists()


@pytest.mark.parametrize("suffix", [".pdf", "-content.md"])
def test_a_document_changed_in_the_backing_directory_becomes_the_user_version(
    ops: Session, wire: Wire, suffix: str
) -> None:
    final = ops.mount.layout.file(A, suffix)
    data = MINE if suffix == ".pdf" else b"# My reading\n"
    final.write_bytes(data)
    ops.init_with_config(None, None)
    ops.destroy("/")
    record = assets(ops)[final.name]
    assert (record["origin"], record["source"]) == ("user", f"papers/{A}/{final.name}")
    assert (record["sha256"], record["size_bytes"]) == (digest(data), len(data))
    assert record["mtime_ns"] == final.stat().st_mtime_ns
    assert slurp(ops, f"/papers/{A}/{final.name}")[0] == data
    assert not (ops.mount.layout.papers / A / "versions").exists()
    assert wire.paths == []


@pytest.mark.parametrize("suffix", list(SNAPSHOTS))
def test_an_edited_snapshot_is_kept_in_versions_and_rebuilt_without_a_request(
    ops: Session, wire: Wire, suffix: str
) -> None:
    final = ops.mount.layout.file(A, suffix)
    managed = final.read_bytes()
    final.write_bytes(b"my edit\n")
    library(ops.mount)
    kept = version(final, digest(b"my edit\n"))
    assert kept.read_bytes() == b"my edit\n"
    assert final.read_bytes() == managed
    found = assets(ops)
    assert found[f"versions/{kept.name}"]["origin"] == "user"
    assert found[final.name]["origin"] == "semantic-scholar"
    assert found[final.name]["source"] == SOURCE + A
    assert found[final.name]["mtime_ns"] == final.stat().st_mtime_ns
    assert wire.paths == []


def test_without_a_stub_an_edited_snapshot_waits_for_its_job(ops: Session) -> None:
    layout = ops.mount.layout
    layout.stub(A).unlink()
    final = layout.file(A, "-metadata.json")
    final.write_bytes(b"{}\n")
    library(ops.mount)
    assert not final.exists()
    assert final.name not in assets(ops)
    assert version(final, digest(b"{}\n")).read_bytes() == b"{}\n"
    assert f"detail:{A}" in wanted(layout, A)


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any directory")
@pytest.mark.parametrize("locked", ["paper", "papers"])
def test_an_unreadable_directory_is_an_io_error_and_changes_no_label(
    ops: Session, locked: str
) -> None:
    layout = ops.mount.layout
    layout.file(B, ".pdf").write_bytes(MINE)
    target = layout.papers / A if locked == "paper" else layout.papers
    labels = ops.mount.store.state
    target.chmod(0)
    try:
        library(ops.mount)
    finally:
        target.chmod(0o755)
    journal = [json.loads(line) for line in ops.mount.journal.text().splitlines()]
    path = f"/papers/{A}" if locked == "paper" else "/papers"
    assert [(r["path"], r["errno"]) for r in journal] == [(path, "EIO")]
    assert ops.mount.store.state == labels
    adopted = assets(ops, B)[f"{B}.pdf"]["origin"] == "user"
    assert adopted is (locked == "paper")
