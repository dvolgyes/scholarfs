import hashlib
import json
import os
import stat as st
from collections.abc import Iterator
from errno import EINVAL, EROFS
from pathlib import Path
from typing import Any

import pytest

from conftest import Fake
from fs_test import POINT, RECORD, Wire, attrs, errno_of, label, names, slurp, stub
from scholarfs.fs.documents import Documents
from scholarfs.nodes.assemble import assemble
from scholarfs.settings.model import Settings
from scholarfs.state.store import Store

A = "a" * 40
ENTRY = f"/collections/retrieval/{A} - Graph retrieval"
OLD = b"%PDF-1.4\nold\n%%EOF\n"
NEW = b"%PDF-1.7\n" + b"n" * 3000 + b"\n%%EOF\n"
WRITE = os.O_WRONLY | os.O_TRUNC


@pytest.fixture
def dropped() -> list[str]:
    return []


@pytest.fixture
def ops(tmp_path: Path, fake: Fake, dropped: list[str]) -> Iterator[Documents]:
    store = Store(tmp_path / "data")
    mount = assemble(store, fake(Wire()), Settings(), point=Path(POINT))
    found = Documents(mount, owner=(1000, 1000), mtime=1, invalidate=dropped.append)
    stub(found, RECORD)
    label(found, A)
    yield found
    mount.pdfs.close()
    store.close()


@pytest.fixture
def folder(ops: Documents) -> Path:
    found = ops.mount.layout.papers / A
    found.mkdir(parents=True, exist_ok=True)
    return found


def short(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def assets(ops: Documents) -> dict[str, Any]:
    found: dict[str, Any] = json.loads(
        ops.mount.layout.file(A, "-manifest.json").read_bytes()
    )["assets"]
    return found


def save(ops: Documents, path: str, data: bytes, flags: int = WRITE) -> None:
    fh = ops.open(path, flags)
    try:
        assert ops.write(path, data, 0, fh) == len(data)
        ops.flush(path, fh)
    finally:
        ops.release(path, fh)


def staged(ops: Documents) -> list[Path]:
    return [p for p in ops.mount.layout.staging.rglob("*") if p.is_file()]


def test_a_written_pdf_is_selected_for_every_alias_and_the_old_one_is_kept(
    ops: Documents, folder: Path, dropped: list[str]
) -> None:
    (folder / f"{A}.pdf").write_bytes(OLD)
    path = f"{ENTRY}/{A}.pdf"
    fh = ops.open(path, WRITE)
    ops.write(path, NEW, 0, fh)
    assert attrs(ops, path)["st_size"] == len(NEW)
    assert attrs(ops, f"/papers/{A}/{A}.pdf")["st_mode"] == st.S_IFREG | 0o644
    assert (folder / f"{A}.pdf").read_bytes() == OLD
    ops.flush(path, fh)
    ops.release(path, fh)
    assert dropped == [path, f"/papers/{A}/{A}.pdf"]
    assert slurp(ops, f"/papers/{A}/{A}.pdf")[0] == NEW
    assert slurp(ops, path)[0] == NEW
    assert dropped[2:] == [f"/papers/{A}/{A}.pdf", path]
    assert names(ops, f"/papers/{A}/versions") == [f"{A}-{short(OLD)}.pdf"]
    assert (folder / "versions" / f"{A}-{short(OLD)}.pdf").read_bytes() == OLD
    record = assets(ops)[f"{A}.pdf"]
    assert (record["origin"], record["source"]) == ("user", path)
    assert record["sha256"] == hashlib.sha256(NEW).hexdigest()
    assert staged(ops) == []


@pytest.mark.parametrize(
    ("name", "data"),
    [
        (f"{A}.pdf", b"<html>login</html>"),
        (f"{A}.pdf", b"%PDF-1.7\ncut short"),
        (f"{A}-content.md", b"# title\n\xff\xfe"),
    ],
)
def test_bytes_of_the_wrong_kind_fail_at_close_and_change_nothing(
    ops: Documents, folder: Path, name: str, data: bytes
) -> None:
    (folder / name).write_bytes(OLD)
    path = f"/papers/{A}/{name}"
    fh = ops.open(path, WRITE)
    ops.write(path, data, 0, fh)
    assert errno_of(ops.flush, path, fh) == EINVAL
    assert ops.release(path, fh) == 0
    assert (folder / name).read_bytes() == OLD
    assert not (folder / "versions").exists()
    assert b"the new content is not" in ops.mount.journal.text()
    assert staged(ops) == []


def test_writing_a_kept_version_selects_it_again_without_a_copy(
    ops: Documents, folder: Path
) -> None:
    pdf = f"/papers/{A}/{A}.pdf"
    save(ops, pdf, OLD)
    first = assets(ops)[f"{A}.pdf"]
    save(ops, pdf, NEW)
    assert assets(ops)[f"versions/{A}-{short(OLD)}.pdf"] == first
    save(ops, pdf, OLD)
    assert (folder / f"{A}.pdf").read_bytes() == OLD
    assert names(ops, f"/papers/{A}/versions") == [f"{A}-{short(NEW)}.pdf"]
    kept = assets(ops)
    assert f"versions/{A}-{short(OLD)}.pdf" not in kept
    assert (
        kept[f"versions/{A}-{short(NEW)}.pdf"]["sha256"]
        == hashlib.sha256(NEW).hexdigest()
    )
    save(ops, pdf, OLD)
    assert names(ops, f"/papers/{A}/versions") == [f"{A}-{short(NEW)}.pdf"]


def test_an_editor_save_through_a_scratch_file_is_one_replacement(
    ops: Documents, folder: Path
) -> None:
    (folder / f"{A}-content.md").write_text("# old\n")
    temp = f"{ENTRY}/.goutputstream-X1"
    fh = ops.create(temp, 0o600, os.O_WRONLY)
    ops.write(temp, "# new ✓\n".encode(), 0, fh)
    ops.flush(temp, fh)
    ops.release(temp, fh)
    assert ".goutputstream-X1" in names(ops, f"/papers/{A}")
    assert attrs(ops, temp)["st_mode"] == st.S_IFREG | 0o644
    assert ops.rename(temp, f"{ENTRY}/{A}-content.md") == 0
    assert (folder / f"{A}-content.md").read_text() == "# new ✓\n"
    assert ".goutputstream-X1" not in names(ops, ENTRY)
    kept = folder / "versions" / f"{A}-{short(b'# old\n')}-content.md"
    assert kept.read_text() == "# old\n"
    assert assets(ops)[f"{A}-content.md"]["media_type"] == "text/markdown"
    assert staged(ops) == []


def test_a_write_onto_part_of_a_document_changes_a_copy_of_it(
    ops: Documents, folder: Path
) -> None:
    (folder / f"{A}-content.md").write_text("abc")
    path = f"/papers/{A}/{A}-content.md"
    save(ops, path, b"X", os.O_RDWR)
    assert (folder / f"{A}-content.md").read_text() == "Xbc"
    fh = ops.open(path, os.O_WRONLY | os.O_APPEND)
    ops.write(path, b"!", 0, fh)
    ops.flush(path, fh)
    ops.release(path, fh)
    assert (folder / f"{A}-content.md").read_text() == "Xbc!"
    assert len(list((folder / "versions").iterdir())) == 2


def test_a_remote_pdf_takes_a_write_without_a_request(ops: Documents) -> None:
    stub(ops, RECORD | {"openAccessPdf": {"url": "http://127.0.0.1:9/a.pdf"}})
    pdf = f"/papers/{A}/{A}.pdf"
    assert attrs(ops, pdf)["st_mode"] == st.S_IFREG | 0o644
    fh = ops.open(pdf, os.O_WRONLY)
    ops.flush(pdf, fh)
    ops.release(pdf, fh)
    assert not ops.mount.layout.file(A, ".pdf").exists()
    save(ops, pdf, NEW, os.O_WRONLY)
    assert ops.mount.layout.file(A, ".pdf").read_bytes() == NEW
    assert not (ops.mount.layout.papers / A / "versions").exists()


def test_a_new_content_file_can_be_created(ops: Documents) -> None:
    path = f"{ENTRY}/{A}-content.md"
    fh = ops.create(path, 0o644)
    ops.write(path, b"# text\n", 0, fh)
    ops.flush(path, fh)
    ops.release(path, fh)
    assert ops.mount.layout.file(A, "-content.md").read_bytes() == b"# text\n"
    assert f"{A}-content.md" in names(ops, ENTRY)


def test_times_modes_and_owners_of_documents_are_ignored(
    ops: Documents, folder: Path
) -> None:
    pdf = folder / f"{A}.pdf"
    pdf.write_bytes(OLD)
    os.utime(pdf, ns=(1, 1))
    path = f"{ENTRY}/{A}.pdf"
    assert ops.utimens(path, (5, 5)) == 0
    assert ops.chmod(path, 0o600) == 0
    assert ops.chown(path, 0, 0) == 0
    assert pdf.stat().st_mtime_ns == 1
    assert errno_of(ops.utimens, f"/papers/{A}/{A}.bib", None) == EROFS


def test_only_documents_and_scratch_files_are_written_in_a_paper_directory(
    ops: Documents, folder: Path
) -> None:
    (folder / "attachments").mkdir()
    (folder / "attachments" / "notes.md").write_text("mine")
    assert errno_of(ops.create, f"/papers/{A}/x.md", 0o644) == EROFS
    assert errno_of(ops.create, f"/papers/{A}/.pdf", 0o644) == EROFS
    assert errno_of(ops.open, f"/papers/{A}/{A}.bib", os.O_WRONLY) == EROFS
    assert errno_of(ops.open, f"/papers/{A}/{A}-abstract.md", os.O_RDWR) == EROFS
    errno_of(ops.rename, f"/papers/{A}/attachments/notes.md", f"/papers/{A}/{A}.pdf")
    assert not (folder / f"{A}.pdf").exists()
    assert (folder / "attachments" / "notes.md").read_text() == "mine"
