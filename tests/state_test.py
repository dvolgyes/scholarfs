import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from collections.abc import Iterator
from datetime import UTC, datetime
from errno import EEXIST
from functools import partial
from pathlib import Path

import pytest

from conftest import once
from scholarfs.disk.replace import replace
from scholarfs.errors import FsError
from scholarfs.state.change import Action, Change
from scholarfs.state.failure import LibraryError
from scholarfs.state.label import Label
from scholarfs.state.gestures.classify import classify as classify_gesture
from scholarfs.state.store import Store
from scholarfs.state.view import Kind, View

A = "a" * 40
B = "b" * 40
AT = datetime(2026, 12, 8, 9, 59, tzinfo=UTC)


def clock() -> datetime:
    return AT


def open_store(root: Path) -> Store:
    return Store(root, clock=clock)


@pytest.fixture
def store(tmp_path: Path) -> Iterator[Store]:
    found = open_store(tmp_path / "data")
    yield found
    found.close()


def create(name: str) -> Change:
    return Change(Action.CREATE, name)


def classify(name: str, paper: str, old: Label | None, new: Label | None) -> Change:
    return Change(Action.CLASSIFY, name, paper, old and str(old), new and str(new))


def library(store: Store) -> dict[str, object]:
    return json.loads((store.root / "library.json").read_text())


def rows(store: Store) -> list[dict[str, object]]:
    return [json.loads(x) for x in store.log.read_text().splitlines()]


def test_transact_writes_spec_shapes(store: Store) -> None:
    store.transact([create("graph-search")])
    store.transact([classify("graph-search", A, None, Label.POSITIVE)])
    assert rows(store)[1] == {
        "id": 2,
        "revision": 2,
        "at": "2026-12-08T09:59:00Z",
        "action": "classify",
        "collection": "graph-search",
        "paper_id": A,
        "from": None,
        "to": "positive",
    }
    assert library(store) == {
        "schema_version": 2,
        "revision": 2,
        "last_event_id": 2,
        "collections": {
            "graph-search": {"sample_revision": 1, "papers": {A: "positive"}}
        },
        "aliases": {},
    }


def test_one_gesture_is_one_revision(store: Store) -> None:
    store.transact([create("x"), create("y")])
    events = store.transact(
        [classify("x", A, None, Label.POSITIVE), classify("y", A, None, Label.HIDDEN)]
    )
    assert [(e.id, e.revision) for e in events] == [(3, 2), (4, 2)]
    assert store.state.collections["x"].sample_revision == 1
    assert store.state.collections["y"].sample_revision == 0


def test_empty_transaction_commits_nothing(store: Store) -> None:
    assert store.transact([]) == []
    assert not store.log.exists()


def test_failed_change_leaves_state_and_log(store: Store) -> None:
    store.transact([create("x")])
    with pytest.raises(ValueError, match="exists"):
        store.transact([create("y"), create("x")])
    assert set(store.state.collections) == {"x"}
    assert len(rows(store)) == 1


def test_second_mount_names_holder_and_changes_nothing(store: Store) -> None:
    store.transact([create("x")])
    before = {p.name: p.read_bytes() for p in store.root.iterdir()}
    with pytest.raises(LibraryError, match="in use by pid"):
        open_store(store.root)
    assert {p.name: p.read_bytes() for p in store.root.iterdir()} == before


def test_replay_after_crash_before_state_write(tmp_path: Path) -> None:
    first = open_store(tmp_path)
    first.transact([create("x")])
    saved = (tmp_path / "library.json").read_bytes()
    first.transact([classify("x", A, None, Label.NEGATIVE)])
    (tmp_path / "library.json").write_bytes(saved)
    first.close()
    second = open_store(tmp_path)
    assert second.state.label("x", A) is Label.NEGATIVE
    assert library(second)["revision"] == 2
    second.close()


def test_torn_tail_drops_its_whole_transaction(tmp_path: Path) -> None:
    first = open_store(tmp_path)
    first.transact([create("x"), create("z")])
    saved = (tmp_path / "library.json").read_bytes()
    first.transact([create("y"), classify("x", A, None, Label.POSITIVE)])
    (tmp_path / "library.json").write_bytes(saved)
    first.log.write_bytes(first.log.read_bytes()[:-10])
    first.close()
    second = open_store(tmp_path)
    assert set(second.state.collections) == {"x", "z"}
    assert [e.revision for e in second.history()] == [1, 1]
    assert second.transact([create("y")])[0].id == 3
    second.close()


def test_unreadable_last_line_with_newline_is_torn(tmp_path: Path) -> None:
    first = open_store(tmp_path)
    first.transact([create("x")])
    first.close()
    with (tmp_path / "history.jsonl").open("ab") as out:
        out.write(b'{"id": 2, "rev\n')
    second = open_store(tmp_path)
    assert len(second.history()) == 1
    second.close()


def test_corrupt_middle_line_refuses_mount(tmp_path: Path) -> None:
    first = open_store(tmp_path)
    first.transact([create("x")])
    first.transact([create("y")])
    first.close()
    log = tmp_path / "history.jsonl"
    log.write_bytes(b"{bad\n" + log.read_bytes().split(b"\n", 1)[1])
    with pytest.raises(LibraryError, match=":1:"):
        open_store(tmp_path)


def test_a_failed_log_sync_leaves_no_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = open_store(tmp_path)
    first.transact([create("x")])
    before = first.log.read_bytes()
    monkeypatch.setattr(os, "fsync", once(os.fsync))
    with pytest.raises(OSError, match="injected"):
        first.transact([create("y")])
    assert first.log.read_bytes() == before
    first.transact([create("z")])
    first.close()
    second = open_store(tmp_path)
    assert set(second.state.collections) == {"x", "z"}
    assert [e.id for e in second.history()] == [1, 2]
    second.close()


def test_bytes_past_the_last_commit_are_cut_before_the_next(tmp_path: Path) -> None:
    first = open_store(tmp_path)
    first.transact([create("x")])
    with first.log.open("ab") as out:
        out.write(b'{"id": 2, "revis')
    first.transact([create("y")])
    first.close()
    second = open_store(tmp_path)
    assert set(second.state.collections) == {"x", "y"}
    assert [e.id for e in second.history()] == [1, 2]
    second.close()


def test_a_failed_state_write_keeps_the_synced_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = open_store(tmp_path)
    first.transact([create("x")])
    monkeypatch.setattr("scholarfs.state.store.replace", once(replace))
    assert first.transact([create("y")])[0].id == 2
    assert set(first.state.collections) == {"x", "y"}
    assert library(first)["revision"] == 1
    assert first.transact([create("z")])[0].id == 3
    assert library(first)["revision"] == 3
    first.close()
    second = open_store(tmp_path)
    assert set(second.state.collections) == {"x", "y", "z"}
    assert [(e.id, e.revision) for e in second.history()] == [(1, 1), (2, 2), (3, 3)]
    second.close()


def test_unknown_schema_refused_and_lock_released(tmp_path: Path) -> None:
    (tmp_path / "library.json").write_text('{"schema_version": 9}')
    with pytest.raises(LibraryError, match="schema_version 9"):
        open_store(tmp_path)
    (tmp_path / "library.json").unlink()
    open_store(tmp_path).close()


def test_migration_from_schema_1(tmp_path: Path) -> None:
    old = {
        "schema_version": 1,
        "reading": {"list": [A]},
        "collections": {
            "x": {
                "papers": {A: "positive"},
                "seen": [B],
                "recommendations": {"ids": [B], "generated_at": "2026-01-01T00:00:00Z"},
            }
        },
        "history": [
            {"at": "t", "action": "create_collection", "collection": "x"},
            {"at": "t", "action": "legacy_note", "collection": "x"},
        ],
    }
    (tmp_path / "library.json").write_text(json.dumps(old))
    store = open_store(tmp_path)
    raw = library(store)
    assert (raw["schema_version"], raw["revision"], raw["last_event_id"]) == (2, 2, 2)
    assert raw["aliases"] == {}
    assert raw["reading"] == {"list": [A]}
    assert "history" not in raw
    cached = json.loads((tmp_path / "cache/recommendations/x.json").read_text())
    assert (cached["ids"], cached["status"]) == ([B], "stale")
    assert [e.revision for e in store.history()] == [1, 2]
    store.transact([classify("x", B, None, Label.HIDDEN)])
    assert store.history()[-1].id == 3
    assert library(store)["collections"] == {
        "x": {"papers": {A: "positive", B: "hidden"}, "sample_revision": 0, "seen": [B]}
    }
    store.close()


def test_alias_moves_labels(store: Store) -> None:
    store.transact([create("x")])
    store.transact([classify("x", A, None, Label.POSITIVE)])
    store.transact([Change(Action.ALIAS, None, A, A, B)])
    assert store.state.label("x", B) is Label.POSITIVE
    assert store.state.label("x", A) is None
    assert store.state.canonical(A) == B
    assert store.state.collections["x"].sample_revision == 2


def test_history_follows_renames(store: Store) -> None:
    store.transact([create("old")])
    store.transact([classify("old", A, None, Label.POSITIVE)])
    store.transact([Change(Action.RENAME, "old", None, "old", "new")])
    store.transact([create("other")])
    found = store.history(collection="new")
    assert [e.change.action for e in found] == [
        "create_collection",
        "classify",
        "rename_collection",
    ]
    assert [e.id for e in store.history(paper=A)] == [2]


def test_remove_needs_empty_collection(store: Store) -> None:
    store.transact([create("x")])
    store.transact([classify("x", A, None, Label.HIDDEN)])
    with pytest.raises(ValueError, match="holds labels"):
        store.transact([Change(Action.REMOVE, "x")])
    store.transact([classify("x", A, Label.HIDDEN, None)])
    store.transact([Change(Action.REMOVE, "x")])
    assert store.state.collections == {}


def test_apply_refuses_incomplete_change(store: Store) -> None:
    with pytest.raises(ValueError, match="cannot apply"):
        store.transact([Change(Action.CLASSIFY, "x")])


def test_concurrent_gestures_plan_from_the_committed_state(store: Store) -> None:
    store.transact([create("c")])
    start = threading.Barrier(2)

    def gesture() -> int | None:
        start.wait()
        try:
            store.commit(
                partial(classify_gesture, dest=View("c", Kind.POSITIVE), paper="p")
            )
        except FsError as error:
            return error.code
        return None

    with ThreadPoolExecutor(2) as pool:
        codes = sorted(pool.map(lambda _: gesture(), range(2)), key=str)
    assert codes == [EEXIST, None]
    assert [e.change.action for e in store.history()] == [
        Action.CREATE,
        Action.CLASSIFY,
    ]


def test_failed_plan_commits_nothing(store: Store) -> None:
    def plan(_: object) -> list[Change]:
        raise FsError(1, "no")

    with pytest.raises(FsError):
        store.commit(plan)
    assert store.history() == []
