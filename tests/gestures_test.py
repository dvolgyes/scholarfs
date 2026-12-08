import stat as st
from collections.abc import Iterator
from errno import EEXIST, EINVAL, ENOENT, ENOTEMPTY, EROFS
from pathlib import Path

import pytest

from conftest import Fake
from fs_test import OUTCOMES, POINT, RECORD, Wire, attrs, errno_of, label, names, stub
from scholarfs.errors import FsError
from scholarfs.fs.fresh import Fresh
from scholarfs.fs.writer import Writer
from scholarfs.nodes.assemble import assemble
from scholarfs.settings.model import Settings
from scholarfs.state.change import Action
from scholarfs.state.gestures.drop import drop
from scholarfs.state.gestures.retitle import retitle
from scholarfs.state.label import Label
from scholarfs.state.store import Store

A = "a" * 40
B = "b" * 40
ENTRY = f"{A} - Graph retrieval"


@pytest.fixture
def wire() -> Wire:
    return Wire()


@pytest.fixture
def dropped() -> list[str]:
    return []


@pytest.fixture
def ops(tmp_path: Path, fake: Fake, wire: Wire, dropped: list[str]) -> Iterator[Writer]:
    store = Store(tmp_path / "data")
    mount = assemble(store, fake(wire), Settings(), point=Path(POINT))
    yield Writer(mount, owner=(1000, 1000), mtime=1, invalidate=dropped.append)
    store.close()


def actions(ops: Writer) -> list[str]:
    return [e.change.action for e in ops.mount.store.history()]


def test_mkdir_creates_a_collection_once(ops: Writer, dropped: list[str]) -> None:
    assert ops.mkdir("/collections/retrieval", 0o755) == 0
    assert "retrieval-hidden" in names(ops, "/collections")
    assert "/collections" not in dropped
    assert "/collections/retrieval-negative-sample" in dropped
    assert errno_of(ops.mkdir, "/collections/retrieval", 0o755) == EEXIST
    assert errno_of(ops.mkdir, "/collections/retrieval-hidden", 0o755) == EEXIST
    assert errno_of(ops.mkdir, "/collections/x-hidden", 0o755) == EINVAL
    assert actions(ops) == [Action.CREATE]


def test_mkdir_of_a_reference_classifies_it(ops: Writer, wire: Wire) -> None:
    ops.mkdir("/collections/retrieval", 0o755)
    assert ops.mkdir("/collections/retrieval/DOI:10.1000%2Fa", 0o755) == 0
    assert ops.mount.store.state.label("retrieval", A) is Label.POSITIVE
    assert names(ops, "/collections/retrieval") == [ENTRY]
    sent = len(wire.paths)
    assert errno_of(ops.mkdir, f"/collections/retrieval/{A}", 0o755) == EEXIST
    assert len(wire.paths) == sent
    assert actions(ops) == [Action.CREATE, Action.CLASSIFY]


def test_mkdir_of_an_unknown_or_malformed_reference_changes_nothing(
    ops: Writer,
) -> None:
    ops.mkdir("/collections/retrieval", 0o755)
    assert errno_of(ops.mkdir, f"/collections/retrieval/{B}", 0o755) == ENOENT
    assert errno_of(ops.mkdir, "/collections/retrieval/notes", 0o755) == EINVAL
    assert errno_of(ops.mkdir, "/papers/x", 0o755) == EROFS
    assert actions(ops) == [Action.CREATE]


def test_collection_rename_and_removal(ops: Writer) -> None:
    label(ops, A)
    assert ops.rename("/collections/retrieval", "/collections/graphs") == 0
    assert set(ops.mount.store.state.collections) == {"graphs"}
    assert errno_of(ops.rmdir, "/collections/graphs") == ENOTEMPTY
    assert errno_of(ops.rename, "/collections/graphs-hidden", "/collections/x") == EROFS
    ops.rmdir(f"/collections/graphs/{ENTRY}")
    ops.rmdir(f"/collections/graphs-hidden/{A}")
    assert ops.rmdir("/collections/graphs") == 0
    assert actions(ops)[-4:] == [
        Action.RENAME,
        Action.CLASSIFY,
        Action.CLASSIFY,
        Action.REMOVE,
    ]


def test_rmdir_hides_then_unlabels(ops: Writer) -> None:
    label(ops, A)
    ops.rmdir(f"/collections/retrieval/{ENTRY}")
    assert ops.mount.store.state.label("retrieval", A) is Label.HIDDEN
    assert errno_of(ops.rmdir, f"/collections/retrieval/{ENTRY}") == ENOENT
    ops.rmdir(f"/collections/retrieval-hidden/{ENTRY}")
    assert ops.mount.store.state.label("retrieval", A) is None


def test_removals_inside_an_entry_are_ignored(ops: Writer) -> None:
    label(ops, A)
    before = actions(ops)
    assert ops.unlink(f"/collections/retrieval/{ENTRY}/paper.bib") == 0
    assert ops.rmdir(f"/collections/retrieval/{ENTRY}/attachments") == 0
    assert actions(ops) == before
    assert errno_of(ops.unlink, "/llms.txt") == EROFS
    assert errno_of(ops.unlink, f"/papers/{A}/paper.bib") == EROFS
    assert errno_of(ops.rmdir, "/search/graphs") == EROFS


def test_move_out_of_a_query_leaves_no_trace_there(ops: Writer) -> None:
    ops.mkdir("/collections/retrieval", 0o755)
    assert names(ops, "/search/graphs") == [*OUTCOMES, ENTRY]
    dest = f"/collections/retrieval-negative-sample/{ENTRY}"
    ops.rename(f"/search/graphs/{ENTRY}", dest)
    assert ops.mount.store.state.label("retrieval", A) is Label.NEGATIVE
    assert ops.rename(f"/search/graphs/{ENTRY}", dest) == 0
    assert actions(ops) == [Action.CREATE, Action.CLASSIFY]


def test_move_between_collections_hides_the_source(ops: Writer) -> None:
    label(ops, A)
    ops.mkdir("/collections/graphs", 0o755)
    ops.rename(f"/collections/retrieval/{ENTRY}", f"/collections/graphs/{ENTRY}")
    state = ops.mount.store.state
    assert state.label("graphs", A) is Label.POSITIVE
    assert state.label("retrieval", A) is Label.HIDDEN


def test_move_refusals(ops: Writer) -> None:
    label(ops, A)
    rec = f"/collections/retrieval-recommendation/{ENTRY}"
    assert errno_of(ops.rename, f"/collections/retrieval/{ENTRY}", rec) == EROFS
    other = f"/collections/retrieval/{B} - x"
    assert errno_of(ops.rename, f"/collections/retrieval/{ENTRY}", other) == EINVAL
    assert errno_of(ops.rename, "/llms.txt", "/collections/retrieval/llms.txt") == EROFS
    assert ops.mount.store.state.label("retrieval", A) is Label.POSITIVE


def test_symlink_classifies_and_reads_as_a_link(ops: Writer) -> None:
    stub(ops, RECORD)
    ops.mkdir("/collections/retrieval", 0o755)
    path = f"/collections/retrieval/{A}"
    assert ops.symlink(path, f"{POINT}/search/graphs/{ENTRY}") == 0
    assert ops.mount.store.state.label("retrieval", A) is Label.POSITIVE
    assert st.S_ISLNK(attrs(ops, path)["st_mode"])
    assert ops.readlink(path) == f"{POINT}/papers/{A}"
    assert st.S_ISDIR(attrs(ops, f"/collections/retrieval/{ENTRY}")["st_mode"])


def test_symlink_refusals(ops: Writer) -> None:
    ops.mkdir("/collections/retrieval", 0o755)
    view = f"/collections/retrieval/{A}"
    assert errno_of(ops.symlink, view, "/nonexistent/refs.bib") == ENOENT
    assert errno_of(ops.symlink, f"/search/q/{A}", f"{POINT}/papers/{A}") == EROFS
    other = f"/collections/retrieval/{B}"
    assert errno_of(ops.symlink, other, "../../paperid/DOI:10.1000%2Fa") == EINVAL
    assert actions(ops) == [Action.CREATE]


def test_generated_directories_accept_moves_out(ops: Writer) -> None:
    assert attrs(ops, "/papers")["st_mode"] & 0o777 == 0o755
    assert attrs(ops, "/search/graphs")["st_mode"] & 0o777 == 0o755


def test_fresh_names_expire() -> None:
    now = [0.0]
    fresh = Fresh(10, clock=lambda: now[0])
    fresh.add("/a", "/t")
    assert fresh.get("/a") == "/t"
    now[0] = 11
    assert fresh.get("/a") is None
    fresh.add("/b", "/u")
    assert fresh.links.keys() == {"/b"}


def test_collection_planners_refuse_conflicts(ops: Writer) -> None:
    label(ops, A)
    ops.mkdir("/collections/graphs", 0o755)
    state = ops.mount.store.state
    assert retitle(state, "graphs", "graphs") == []
    with pytest.raises(FsError) as taken:
        retitle(state, "graphs", "retrieval-hidden")
    with pytest.raises(FsError) as invalid:
        retitle(state, "graphs", "x-hidden")
    with pytest.raises(FsError) as missing:
        drop(state, "nothing")
    assert [taken.value.code, invalid.value.code, missing.value.code] == [
        EEXIST,
        EINVAL,
        ENOENT,
    ]
