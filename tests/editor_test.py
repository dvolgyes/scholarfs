import os
import stat as st
from collections.abc import Iterator
from errno import EBADF, EFBIG, EINVAL, ENOENT, ENOTEMPTY, EROFS
from pathlib import Path

import pytest

from conftest import Fake
from fs_test import POINT, RECORD, Wire, attrs, errno_of, label, names, stub
from scholarfs.actions.accept import accept
from scholarfs.errors import FsError
from scholarfs.fs.editor import Editor
from scholarfs.nodes.assemble import assemble
from scholarfs.settings.limits import Limits
from scholarfs.settings.model import Settings
from scholarfs.state.change import Action
from scholarfs.state.label import Label
from scholarfs.state.store import Store
from scholarfs.state.view import View
from scholarfs.store.editable import editable

A = "a" * 40
B = "b" * 40
ENTRY = f"/collections/retrieval/{A} - Graph retrieval"
NOTES = f"{ENTRY}/attachments"
BIB = b"@article{graphs, title={Graph retrieval}, doi={10.1000/a}}\n"
TWICE = BIB + f"@misc{{{A}, s2paperid={{{A}}}}}\n".encode()


@pytest.fixture
def wire() -> Wire:
    return Wire()


@pytest.fixture
def dropped() -> list[str]:
    return []


@pytest.fixture
def ops(tmp_path: Path, fake: Fake, wire: Wire, dropped: list[str]) -> Iterator[Editor]:
    store = Store(tmp_path / "data")
    settings = Settings(limits=Limits(bibtex_max_bytes=256))
    mount = assemble(store, fake(wire), settings, point=Path(POINT))
    yield Editor(mount, owner=(1000, 1000), mtime=1, invalidate=dropped.append)
    store.close()


@pytest.fixture
def saved(ops: Editor) -> Path:
    stub(ops, RECORD)
    label(ops, A)
    notes = ops.mount.layout.papers / A / "attachments"
    notes.mkdir(parents=True)
    (notes / "notes.md").write_text("old")
    return notes


def actions(ops: Editor) -> list[str]:
    return [e.change.action for e in ops.mount.store.history()]


def put(ops: Editor, path: str, data: bytes) -> int:
    fh = ops.create(path, 0o600, os.O_WRONLY)
    assert ops.write(path, data, 0, fh) == len(data)
    return fh


def close(ops: Editor, path: str, fh: int) -> None:
    try:
        ops.flush(path, fh)
    finally:
        ops.release(path, fh)


def test_a_dropped_bibliography_labels_its_papers_once(
    ops: Editor, wire: Wire, dropped: list[str]
) -> None:
    ops.mkdir("/collections/retrieval", 0o755)
    path = "/collections/retrieval/refs.bib"
    fh = put(ops, path, TWICE)
    assert attrs(ops, path)["st_mode"] == st.S_IFREG | 0o644
    assert attrs(ops, path)["st_size"] == len(TWICE)
    assert ops.read(path, 9, 0, fh) == TWICE[:9]
    close(ops, path, fh)
    assert ops.mount.store.state.label("retrieval", A) is Label.POSITIVE
    assert actions(ops) == [Action.CREATE, Action.CLASSIFY]
    assert wire.paths.count("/graph/v1/paper/batch") == 1
    assert "/collections/retrieval" in dropped
    assert errno_of(ops.getattr, path) == ENOENT
    assert names(ops, "/collections/retrieval") == [f"{A} - Graph retrieval"]


def test_a_second_flush_imports_only_new_bytes(ops: Editor, wire: Wire) -> None:
    ops.mkdir("/collections/retrieval", 0o755)
    path = "/collections/retrieval/refs.bib"
    fh = put(ops, path, BIB)
    ops.flush(path, fh)
    sent = len(wire.paths)
    ops.flush(path, fh)
    ops.release(path, fh)
    assert len(wire.paths) == sent
    assert actions(ops) == [Action.CREATE, Action.CLASSIFY]


@pytest.mark.parametrize(
    "data",
    [b"", b"not bibtex at all", b"@misc{nothing, title={No identity}}\n"],
)
def test_a_bad_drop_fails_at_close_and_commits_nothing(
    ops: Editor, data: bytes
) -> None:
    ops.mkdir("/collections/retrieval", 0o755)
    path = "/collections/retrieval/refs.bib"
    fh = put(ops, path, data)
    assert errno_of(ops.flush, path, fh) == EINVAL
    assert errno_of(ops.flush, path, fh) == EINVAL
    ops.release(path, fh)
    assert actions(ops) == [Action.CREATE]
    assert b"refs.bib" in ops.mount.journal.text()


def test_a_drop_above_the_limit_is_refused(ops: Editor) -> None:
    ops.mkdir("/collections/retrieval", 0o755)
    path = "/collections/retrieval/refs.bib"
    fh = put(ops, path, b"@")
    assert errno_of(ops.write, path, b"x", 256, fh) == EFBIG
    assert errno_of(ops.truncate, path, 257, fh) == EFBIG
    assert ops.truncate(None, 0, fh) == 0
    ops.release(path, fh)


def test_files_are_created_only_in_views_and_attachments(
    ops: Editor, saved: Path
) -> None:
    assert errno_of(
        ops.create, "/collections/retrieval-recommendation/r.bib", 0o644
    ) == (EROFS)
    assert errno_of(ops.create, f"/papers/{A}/x.md", 0o644) == EROFS
    assert errno_of(ops.create, "/collections/x.bib", 0o644) == EROFS
    assert errno_of(ops.mkdir, f"/papers/{A}/attachments/figs/deep", 0o755) == ENOENT
    assert not list(saved.parent.glob("x.md"))


def test_attachments_behave_as_on_disk(ops: Editor, saved: Path) -> None:
    close(ops, f"{NOTES}/new.md", put(ops, f"{NOTES}/new.md", b"fresh"))
    assert (saved / "new.md").read_bytes() == b"fresh"
    assert ops.mkdir(f"{NOTES}/figs", 0o755) == 0
    assert ops.rename(f"{NOTES}/new.md", f"/papers/{A}/attachments/figs/new.md") == 0
    assert (saved / "figs" / "new.md").read_bytes() == b"fresh"
    assert names(ops, f"/papers/{A}/attachments") == ["figs", "notes.md"]
    assert attrs(ops, f"{NOTES}/figs")["st_mode"] == st.S_IFDIR | 0o755
    fh = ops.open(f"{NOTES}/notes.md", os.O_RDWR)
    assert ops.write(None, b"new", 0, fh) == 3
    assert ops.truncate(None, 2, fh) == 0
    ops.fsync(None, 0, fh)
    close(ops, f"{NOTES}/notes.md", fh)
    assert (saved / "notes.md").read_bytes() == b"ne"
    assert ops.truncate(f"{NOTES}/notes.md", 0) == 0
    assert (saved / "notes.md").read_bytes() == b""
    assert errno_of(ops.rename, f"{NOTES}/gone.md", f"{NOTES}/x.md") == ENOENT
    assert errno_of(ops.rename, f"/papers/{A}/{A}.bib", f"{NOTES}/x.md") == EROFS
    assert errno_of(ops.rename, NOTES, f"{NOTES}/figs/x") == EROFS


def test_metadata_changes_reach_only_reader_files(ops: Editor, saved: Path) -> None:
    note = f"{NOTES}/notes.md"
    assert ops.utimens(note, (5_000_000_000, 7_000_000_000)) == 0
    assert (saved / "notes.md").stat().st_mtime_ns == 7_000_000_000
    assert ops.utimens(note, None) == 0
    assert (saved / "notes.md").stat().st_mtime_ns > 7_000_000_000
    assert ops.chmod(note, 0o600) == 0
    assert ops.chown(note, 0, 0) == 0
    assert (saved / "notes.md").stat().st_mode & 0o777 != 0o600
    managed = f"/papers/{A}/{A}.bib"
    assert errno_of(ops.chmod, managed, 0o600) == EROFS
    assert errno_of(ops.utimens, managed, None) == EROFS
    assert errno_of(ops.open, managed, os.O_WRONLY) == EROFS
    assert errno_of(ops.truncate, managed, 0) == EROFS


def test_a9_removal_of_a_note_is_refused_or_ignored(ops: Editor, saved: Path) -> None:
    assert errno_of(ops.unlink, f"/papers/{A}/attachments/notes.md") == EROFS
    assert ops.unlink(f"{NOTES}/notes.md") == 0
    assert ops.rmdir(NOTES) == 0
    assert (saved / "notes.md").read_text() == "old"
    assert "notes.md" in names(ops, f"/papers/{A}/attachments")


def test_a21_an_editor_saves_through_scratch_files(ops: Editor, saved: Path) -> None:
    swap = f"{NOTES}/.notes.md.swp"
    staging = ops.mount.layout.staging
    fh = put(ops, swap, b"swap")
    assert (staging / "papers" / A / "attachments" / ".notes.md.swp").exists()
    assert ".notes.md.swp" in names(ops, f"/papers/{A}/attachments")
    assert attrs(ops, swap)["st_mode"] == st.S_IFREG | 0o644
    assert ops.chmod(swap, 0o600) == 0
    temp = f"{NOTES}/.goutputstream-X1"
    close(ops, temp, put(ops, temp, b"new"))
    assert ops.rename(temp, f"{NOTES}/notes.md") == 0
    close(ops, swap, fh)
    assert ops.unlink(swap) == 0
    assert (saved / "notes.md").read_bytes() == b"new"
    assert names(ops, NOTES) == ["notes.md"]
    assert sorted(p.name for p in saved.iterdir()) == ["notes.md"]
    assert not [p for p in staging.rglob("*") if p.is_file()]


def test_a_staged_directory_does_not_show(ops: Editor, saved: Path) -> None:
    (ops.mount.layout.staging / "papers" / A / "attachments" / "left").mkdir(
        parents=True
    )
    assert names(ops, NOTES) == ["notes.md"]


def test_a_link_to_an_outside_bibliography_imports_it(
    ops: Editor, tmp_path: Path, dropped: list[str]
) -> None:
    ops.mkdir("/collections/retrieval", 0o755)
    source = tmp_path / "refs.bib"
    source.write_bytes(BIB)
    path = "/collections/retrieval/refs.bib"
    assert ops.symlink(path, str(source)) == 0
    assert ops.mount.store.state.label("retrieval", A) is Label.POSITIVE
    assert ops.readlink(path) == str(source)
    assert "/collections/retrieval" in dropped


def test_a_link_to_anything_but_a_small_bibliography_is_refused(
    ops: Editor, tmp_path: Path
) -> None:
    ops.mkdir("/collections/retrieval", 0o755)
    big = tmp_path / "big.bib"
    big.write_bytes(BIB * 10)
    fifo = tmp_path / "pipe"
    os.mkfifo(fifo)
    path = "/collections/retrieval/refs.bib"
    assert errno_of(ops.symlink, path, str(big)) == EFBIG
    assert errno_of(ops.symlink, path, str(fifo)) == EINVAL
    assert errno_of(ops.symlink, path, str(tmp_path)) == EINVAL
    assert errno_of(ops.symlink, path, str(tmp_path / "none.bib")) == ENOENT
    assert errno_of(ops.symlink, f"/papers/{B}", str(big)) == EROFS
    assert actions(ops) == [Action.CREATE]


def test_rmdir_in_attachments_follows_removal(ops: Editor, saved: Path) -> None:
    (saved / "figs").mkdir()
    (saved / "figs" / "a.png").write_bytes(b"png")
    assert errno_of(ops.rmdir, f"/papers/{A}/attachments/figs") == EROFS
    assert ops.rmdir(f"{NOTES}/figs") == 0
    assert (saved / "figs" / "a.png").exists()
    assert errno_of(ops.rmdir, "/collections/retrieval") == ENOTEMPTY


def test_read_handles_refuse_writes_and_gestures_still_apply(
    ops: Editor, saved: Path
) -> None:
    fh = ops.open(f"{NOTES}/notes.md", os.O_RDONLY)
    assert ops.read(None, 9, 0, fh) == b"old"
    assert errno_of(ops.write, None, b"x", 0, fh) == EBADF
    ops.release(None, fh)
    assert ops.rename("/collections/retrieval", "/collections/ranking") == 0
    assert ops.mount.store.state.label("ranking", A) is Label.POSITIVE


def test_an_open_drop_takes_truncation_and_times(ops: Editor) -> None:
    ops.mkdir("/collections/retrieval", 0o755)
    path = "/collections/retrieval/refs.bib"
    fh = put(ops, path, BIB + b"junk")
    assert ops.truncate(None, len(BIB), fh) == 0
    assert ops.utimens(path, None) == 0
    assert ops.chown(path, 0, 0) == 0
    close(ops, path, fh)
    assert ops.mount.store.state.label("retrieval", A) is Label.POSITIVE


def test_an_import_checks_its_own_size(ops: Editor) -> None:
    ops.mkdir("/collections/retrieval", 0o755)
    dest = View.find("retrieval", ops.mount.store.state)
    assert dest is not None
    with pytest.raises(FsError) as err:
        accept(ops.mount, dest, BIB * 10)
    assert err.value.code == EFBIG


def test_only_attachments_and_staging_hold_reader_files(ops: Editor) -> None:
    layout = ops.mount.layout
    assert editable(layout, layout.papers / A / "attachments" / "n.md")
    assert editable(layout, layout.staging / "papers" / A / "attachments" / "x~")
    assert not editable(layout, layout.papers / A / "attachments")
    assert not editable(layout, layout.papers / A / f"{A}.bib")
    assert not editable(layout, layout.data / "library.json")
