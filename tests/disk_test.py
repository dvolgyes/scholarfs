import os
from collections.abc import Callable
from pathlib import Path

import pytest

from scholarfs.disk.exists import exists
from scholarfs.disk.isdir import isdir
from scholarfs.disk.isfile import isfile
from scholarfs.disk.islink import islink


def test_a_file_a_folder_and_a_link_are_told_apart(tmp_path: Path) -> None:
    (tmp_path / "f").write_bytes(b"x")
    (tmp_path / "d").mkdir()
    (tmp_path / "l").symlink_to("f")
    probes = (exists, isfile, isdir, islink)
    assert [p(tmp_path / "f") for p in probes] == [True, True, False, False]
    assert [p(tmp_path / "d") for p in probes] == [True, False, True, False]
    assert [p(tmp_path / "l") for p in probes] == [True, True, False, True]


@pytest.mark.parametrize("name", ["missing", "f/below", "dangling", "loop"])
def test_an_absent_path_is_false(tmp_path: Path, name: str) -> None:
    (tmp_path / "f").write_bytes(b"x")
    (tmp_path / "dangling").symlink_to("missing")
    (tmp_path / "loop").symlink_to("loop")
    path = tmp_path / name
    assert not (exists(path) or isfile(path) or isdir(path))


def test_a_dangling_link_is_a_link(tmp_path: Path) -> None:
    (tmp_path / "l").symlink_to("missing")
    assert islink(tmp_path / "l")
    assert not islink(tmp_path / "missing")


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any directory")
@pytest.mark.parametrize("probe", [exists, isfile, isdir, islink])
def test_a_path_in_a_locked_folder_raises(
    tmp_path: Path, probe: Callable[[Path], bool]
) -> None:
    locked = tmp_path / "locked"
    locked.mkdir()
    (locked / "f").write_bytes(b"x")
    locked.chmod(0)
    try:
        with pytest.raises(PermissionError):
            probe(locked / "f")
    finally:
        locked.chmod(0o755)
