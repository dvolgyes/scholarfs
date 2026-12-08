import inspect
import os
from collections.abc import Iterator
from pathlib import Path
from typing import cast

import pytest

from conftest import Fake
from fs_test import POINT, Wire
from scholarfs._vendor.mfusepy import FuseCapability, fuse_conn_info, fuse_operations
from scholarfs.fs.session import Session
from scholarfs.nodes.assemble import assemble
from scholarfs.settings.model import Settings
from scholarfs.state.failure import LibraryError
from scholarfs.state.store import Store


class Conn:
    def __init__(self, *, offered: bool) -> None:
        self.offered = offered
        self.asked: list[FuseCapability] = []

    def enable_capability(self, capability: FuseCapability) -> bool:
        self.asked.append(capability)
        return self.offered


@pytest.fixture
def data(tmp_path: Path) -> Path:
    return tmp_path / "data"


@pytest.fixture
def ops(data: Path, fake: Fake) -> Iterator[Session]:
    store = Store(data)
    mount = assemble(store, fake(Wire()), Settings(), point=Path(POINT))
    yield Session(mount, owner=(1000, 1000), mtime=1, invalidate=print)
    store.close()


def test_every_callback_that_libfuse_sees_is_a_method(ops: Session) -> None:
    bound = {name: getattr(ops, name, None) for name, *_ in fuse_operations._fields_}
    wrong = [
        name
        for name, value in bound.items()
        if value is not None and not inspect.ismethod(value)
    ]
    assert wrong == []


@pytest.mark.parametrize("offered", [True, False])
def test_start_asks_for_parallel_lookups_and_empties_staging(
    ops: Session, data: Path, *, offered: bool
) -> None:
    left = data / ".staging" / "papers" / "x" / ".notes.md.swp"
    left.parent.mkdir(parents=True)
    left.write_text("old")
    conn = Conn(offered=offered)
    ops.init_with_config(cast(fuse_conn_info, conn), None)
    assert conn.asked == [FuseCapability.PARALLEL_DIROPS]
    assert not (data / ".staging").exists()
    assert (
        data / ".lock"
    ).read_text() == f"pid {os.getpid()} on {os.uname().nodename}\n"


def test_start_without_a_connection(ops: Session, data: Path) -> None:
    ops.init_with_config(None, None)
    assert not (data / ".staging").exists()


def test_end_discards_scratch_files_and_releases_the_library(
    ops: Session, data: Path
) -> None:
    (data / ".staging").mkdir()
    (data / ".staging" / "4913").write_text("")
    with pytest.raises(LibraryError, match="in use by pid"):
        Store(data)
    ops.destroy("/")
    assert not (data / ".staging").exists()
    Store(data).close()


def test_a_link_in_place_of_staging_is_not_followed(
    ops: Session, data: Path, tmp_path: Path
) -> None:
    kept = tmp_path / "kept"
    kept.mkdir()
    (kept / "file").write_text("mine")
    (data / ".staging").symlink_to(kept)
    with pytest.raises(LibraryError, match="is a link"):
        ops.destroy("/")
    assert (kept / "file").read_text() == "mine"
