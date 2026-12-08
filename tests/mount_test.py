import errno
import fcntl
import json
import os
import shutil
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from scholarfs.commands.credential import ENV
from scholarfs.state.failure import LibraryError
from scholarfs.state.store import Store

pytestmark = pytest.mark.skipif(
    not (shutil.which("fusermount3") and os.access("/dev/fuse", os.R_OK | os.W_OK)),
    reason="needs libfuse 3 and /dev/fuse",
)


def until(check: Callable[[], bool], *, what: str) -> None:
    deadline = time.monotonic() + 15
    while not check():
        if time.monotonic() > deadline:
            raise TimeoutError(what)
        time.sleep(0.05)


def free(data: Path) -> bool:
    try:
        Store(data).close()
    except LibraryError:
        return False
    return True


def scholarfs(*args: str | Path) -> subprocess.Popen[str]:
    env = {k: v for k, v in os.environ.items() if k != ENV}
    cmd = [sys.executable, "-m", "scholarfs", *map(str, args)]
    return subprocess.Popen(cmd, env=env, text=True, stderr=subprocess.PIPE)


@pytest.fixture
def places(tmp_path: Path) -> Iterator[tuple[Path, Path]]:
    data, point = tmp_path / "data", tmp_path / "point"
    point.mkdir()
    yield data, point
    if os.path.ismount(point):
        subprocess.run(["fusermount3", "-u", point], check=False)


def test_a_mount_serves_gestures_and_releases_the_library(
    places: tuple[Path, Path],
) -> None:
    data, point = places
    proc = scholarfs("mount", "-d", data, "-m", point, "-f")
    until(lambda: os.path.ismount(point), what="the mount")
    staged = data / ".staging" / "left"
    assert "collections" in os.listdir(point)
    (point / "collections" / "retrieval").mkdir()
    with pytest.raises(OSError, match="Read-only"):
        (point / "papers" / "x").mkdir()
    with (point / ".paperfs" / "log.jsonl").open() as log:
        assert json.loads(log.readline())["path"] == "/papers/x"
    with (point / "llms.txt").open("rb") as text:
        fcntl.lockf(text, fcntl.LOCK_SH)
    with pytest.raises(OSError) as refused:
        with (point / "collections" / "retrieval" / "refs.bib").open("w") as drop:
            drop.write("not a bibliography")
    assert refused.value.errno == errno.EINVAL
    second = scholarfs("mount", "-d", data, "-m", point, "-f")
    assert second.wait(timeout=30) == 1
    assert second.stderr is not None and "is in use by" in second.stderr.read()
    staged.parent.mkdir()
    staged.write_text("")
    subprocess.run(["fusermount3", "-u", point], check=True)
    assert proc.wait(timeout=30) == 0
    assert not staged.parent.exists()
    library = json.loads((data / "library.json").read_text())
    assert list(library["collections"]) == ["retrieval"]
    assert free(data)


def test_a_detached_mount_holds_the_library_in_its_daemon(
    places: tuple[Path, Path],
) -> None:
    data, point = places
    cli = scholarfs("mount", "-d", data, "-m", point)
    assert cli.wait(timeout=30) == 0
    assert os.path.ismount(point)
    holder = (data / ".lock").read_text()
    pid = int(holder.split()[1])
    assert pid != cli.pid
    os.kill(pid, 0)
    assert not free(data)
    subprocess.run(["fusermount3", "-u", point], check=True)
    until(lambda: free(data), what="the lock release")
