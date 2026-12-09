import dataclasses
import errno
import fcntl
import json
import os
import shutil
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from ipaddress import IPv4Address
from pathlib import Path

import httpx2
import pytest

from scholarfs._vendor.mfusepy import fuse_invalidate_path
from scholarfs.cli import OPENALEX
from scholarfs.commands.credential import ENV
from scholarfs.commands.options import options
from scholarfs.fs.bridge import Bridge
from scholarfs.fs.session import Session
from scholarfs.net.api import Api
from scholarfs.net.budget import Budget
from scholarfs.net.gate import Gate
from scholarfs.nodes.assemble import assemble
from scholarfs.pdf.fetcher import Fetcher
from scholarfs.pdf.guarded import Guarded
from scholarfs.s2.connect import BASE
from scholarfs.settings.model import Settings
from scholarfs.state.change import Action, Change
from scholarfs.state.failure import LibraryError
from scholarfs.state.store import Store
from scholarfs.store.layout import Layout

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


def scholarfs(
    *args: str | Path, extra: dict[str, str] | None = None
) -> subprocess.Popen[str]:
    """Run the CLI with no API key, from a folder without dotenv files."""
    env = {k: v for k, v in os.environ.items() if k not in {ENV, OPENALEX}}
    cmd = [sys.executable, "-m", "scholarfs", *map(str, args)]
    return subprocess.Popen(
        cmd,
        env=env | (extra or {}),
        cwd=Path(__file__).parent / "data",
        text=True,
        stderr=subprocess.PIPE,
    )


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
    proc = scholarfs("-d", data, point, "-f")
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
    second = scholarfs("-d", data, point, "-f")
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
    cli = scholarfs("-d", data, point)
    assert cli.wait(timeout=30) == 0
    assert os.path.ismount(point)
    holder = (data / ".lock").read_text()
    pid = int(holder.split()[1])
    assert pid != cli.pid
    os.kill(pid, 0)
    assert not free(data)
    subprocess.run(["fusermount3", "-u", point], check=True)
    until(lambda: free(data), what="the lock release")
    until(lambda: not Path(f"/proc/{pid}").exists(), what="the daemon exit")


def harness(data: str, point: str, key: str, url: str) -> None:
    """Mount ``data`` at ``point`` with one positive paper whose PDF is at ``url``."""
    store = Store(Path(data))
    path = Layout(store.root).stub(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"paperId": key, "openAccessPdf": {"url": url}}))
    store.transact(
        [
            Change(Action.CREATE, "retrieval"),
            Change(Action.CLASSIFY, "retrieval", key, None, "positive"),
        ]
    )
    refuse = httpx2.MockTransport(lambda _: httpx2.Response(503))
    api = Api(BASE, httpx2.Client(transport=refuse), Gate(Budget(slots=1)))
    settings = Settings()
    mount = assemble(store, api, settings, point=Path(point))
    mount.pdfs.close()
    fetcher = Fetcher(
        settings.net,
        Guarded(allowed=lambda ip: ip == IPv4Address("127.0.0.1")),
        mount.locks,
    )
    ops = Session(
        dataclasses.replace(mount, pdfs=fetcher),
        owner=(os.getuid(), os.getgid()),
        mtime=time.time_ns(),
        invalidate=fuse_invalidate_path,
    )
    Bridge(ops, point, **options(settings.kernel, foreground=True))


def test_the_first_open_of_a_remote_pdf_saves_it_and_fstat_sees_its_size(
    places: tuple[Path, Path],
) -> None:
    from pdf_test import PDF, Server

    data, point = places
    key = "d" * 40
    server = Server("127.0.0.1")
    server.routes["/a.pdf"] = (200, {}, PDF)
    cmd = [sys.executable, __file__, data, point, key, server.url("/a.pdf")]
    proc = subprocess.Popen(cmd, text=True, stderr=subprocess.PIPE)
    try:
        until(lambda: os.path.ismount(point), what="the mount")
        pdf = point / "papers" / key / f"{key}.pdf"
        assert pdf.stat().st_size == 0
        assert server.seen == []
        with pdf.open("rb") as file:
            assert os.fstat(file.fileno()).st_size == len(PDF)
            assert file.read() == PDF
        assert pdf.stat().st_size == len(PDF)
        assert len(server.seen) == 1
        assert (data / "papers" / key / f"{key}.pdf").read_bytes() == PDF
    finally:
        subprocess.run(["fusermount3", "-u", point], check=False)
        proc.wait(timeout=30)
        server.close()


def test_the_reader_replaces_documents_through_the_kernel(
    places: tuple[Path, Path],
) -> None:
    from pdf_test import PDF, Server

    data, point = places
    key = "e" * 40
    server = Server("127.0.0.1")
    server.routes["/a.pdf"] = (200, {}, PDF)
    cmd = [sys.executable, __file__, data, point, key, server.url("/a.pdf")]
    proc = subprocess.Popen(cmd, text=True, stderr=subprocess.PIPE)
    try:
        until(lambda: os.path.ismount(point), what="the mount")
        folder = point / "papers" / key
        mine = b"%PDF-1.5\nmine\n%%EOF\n"
        (folder / f"{key}.pdf").write_bytes(mine)
        assert (folder / f"{key}.pdf").stat().st_size == len(mine)
        (folder / f"{key}.pdf").write_bytes(PDF)
        assert (folder / f"{key}.pdf").read_bytes() == PDF
        assert [p.read_bytes() for p in (folder / "versions").iterdir()] == [mine]
        with pytest.raises(OSError, match="Invalid argument") as error:
            (folder / f"{key}.pdf").write_bytes(b"<html>")
        assert error.value.errno == errno.EINVAL
        temp = folder / ".goutputstream-1"
        temp.write_text("# mine\n")
        temp.replace(folder / f"{key}-content.md")
        assert (folder / f"{key}-content.md").read_text() == "# mine\n"
        assert temp.name not in os.listdir(folder)
        assert server.seen == []
        assert (data / "papers" / key / f"{key}.pdf").read_bytes() == PDF
    finally:
        subprocess.run(["fusermount3", "-u", point], check=False)
        proc.wait(timeout=30)
        server.close()


def trailer(path: Path) -> tuple[int, bytes]:
    with path.open("rb", buffering=0) as file:
        size = os.fstat(file.fileno()).st_size
        file.seek(-6, os.SEEK_END)
        return size, file.read(6)


@pytest.mark.parametrize("together", [True, False])
def test_two_aliases_share_one_download_of_unknown_length(
    places: tuple[Path, Path], together: bool
) -> None:
    from pdf_test import PDF, Server

    data, point = places
    key = "f" * 40
    server = Server("127.0.0.1")
    server.delay = 0.5
    server.routes["/a.pdf"] = (200, {"Content-Length": ""}, PDF)
    cmd = [sys.executable, __file__, data, point, key, server.url("/a.pdf")]
    proc = subprocess.Popen(cmd, text=True, stderr=subprocess.PIPE)
    try:
        until(lambda: os.path.ismount(point), what="the mount")
        canonical = point / "papers" / key / f"{key}.pdf"
        (entry,) = os.listdir(point / "collections" / "retrieval")
        alias = point / "collections" / "retrieval" / entry / f"{key}.pdf"
        assert [p.stat().st_size for p in (canonical, alias)] == [0, 0]
        assert server.seen == []
        with ThreadPoolExecutor(2 if together else 1) as pool:
            found = list(pool.map(trailer, (canonical, alias)))
        assert found == [(len(PDF), b"%%EOF\n")] * 2
        assert len(server.seen) == 1
        assert [p.stat().st_size for p in (canonical, alias)] == [len(PDF)] * 2
    finally:
        subprocess.run(["fusermount3", "-u", point], check=False)
        proc.wait(timeout=30)
        server.close()


def test_a_change_behind_the_kernel_shows_within_the_cache_timeouts(
    places: tuple[Path, Path],
) -> None:
    data, point = places
    key = "c" * 40
    kernel = Settings().kernel
    cmd = [sys.executable, __file__, data, point, key, "http://127.0.0.1:9/a.pdf"]
    proc = subprocess.Popen(cmd, text=True, stderr=subprocess.PIPE)
    try:
        until(lambda: os.path.ismount(point), what="the mount")
        shown = point / "papers" / key / "notes.txt"
        backing = data / "papers" / key / "notes.txt"
        assert not shown.exists()
        started = time.monotonic()
        backing.parent.mkdir(parents=True, exist_ok=True)
        backing.write_text("one\n")
        until(shown.exists, what="the new name")
        assert time.monotonic() - started < kernel.negative_timeout + 1
        assert shown.stat().st_size == len("one\n")
        started = time.monotonic()
        backing.write_text("second\n")
        until(lambda: shown.stat().st_size == len("second\n"), what="the new size")
        assert time.monotonic() - started < kernel.attr_timeout + 1
        backing.write_text("the third line\n")
        assert shown.read_text() == "the third line\n"
    finally:
        subprocess.run(["fusermount3", "-u", point], check=False)
        proc.wait(timeout=30)


if __name__ == "__main__":
    harness(*sys.argv[1:5])
