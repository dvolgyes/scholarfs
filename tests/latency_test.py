"""Live latency of a fresh mount, against curl on the same PDF URLs.

Run with ``SCHOLARFS_LATENCY=1 uv run pytest tests/latency_test.py -p no:xdist -p no:randomly``.
Set ``SCHOLARFS_LATENCY_REPORT`` to a path to keep the timings as JSON.
The bounds are loose: they catch pathologies, not small regressions.
"""

import errno
import hashlib
import json
import os
import shutil
import statistics
import subprocess
import sys
import time
from collections.abc import Callable, Generator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from scholarfs.commands.credential import ENV
from scholarfs.commands.secret import secret

pytestmark = pytest.mark.skipif(
    os.environ.get("SCHOLARFS_LATENCY") != "1",
    reason="sends live requests for minutes; set SCHOLARFS_LATENCY=1",
)

CASES = {
    "ARXIV:1706.03762": "https://arxiv.org/pdf/1706.03762",
    "DOI:10.1038%2Fs41586-021-03819-2": "https://www.nature.com/articles/s41586-021-03819-2.pdf",
    "DOI:10.3389%2Ffnins.2018.00777": "https://www.frontiersin.org/articles/10.3389/fnins.2018.00777/pdf",
    "DOI:10.1186%2Fs13059-014-0550-8": "https://genomebiology.biomedcentral.com/counter/pdf/10.1186/s13059-014-0550-8",
}
CHUNK = 1 << 20
ATTEMPTS = 4
RETRY = 61


def timed[T](work: Callable[[], T]) -> tuple[float, T]:
    start = time.perf_counter()
    found = work()
    return time.perf_counter() - start, found


def slurp(path: Path) -> bytes:
    with path.open("rb", buffering=0) as stream:
        return b"".join(iter(lambda: stream.read(CHUNK), b""))


def curl(url: str, out: Path) -> dict[str, Any]:
    fmt = "%{time_connect} %{time_starttransfer} %{time_total}"
    cmd = ["curl", "-sSfL", "--max-redirs", "5", "-o", out, "-w", fmt, url]
    done = subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=300)
    connect, first, total = map(float, done.stdout.split())
    body = out.read_bytes()
    return {
        "connect": connect,
        "first_byte": first,
        "total": total,
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
    }


@contextmanager
def mounted(root: Path) -> Generator[tuple[Path, Path, float]]:
    """Mount a fresh store; yield its data directory, mountpoint and startup seconds."""
    data, point = root / "data", root / "point"
    point.mkdir(parents=True)
    cmd = [sys.executable, "-m", "scholarfs", "mount", "-d", data, "-m", point, "-f"]
    with (root / "mount.log").open("w") as log:
        start = time.perf_counter()
        proc = subprocess.Popen(cmd, stderr=log)
        while not point.is_mount():
            assert proc.poll() is None, f"the mount stopped; see {root / 'mount.log'}"
            assert time.perf_counter() - start < 30, "the mount did not start"
            time.sleep(0.01)
        try:
            yield data, point, time.perf_counter() - start
        finally:
            subprocess.run(["fusermount3", "-u", point], check=False)
            proc.wait(timeout=60)


def resolve(point: Path, ref: str) -> tuple[list[float], str]:
    """Resolve ``ref``; retry an ``EIO`` after the failure memo, as S2 throttles anonymous clients."""
    tries: list[float] = []
    while True:
        start = time.perf_counter()
        try:
            target = (point / "paperid" / ref).readlink()
        except OSError as exc:
            tries.append(time.perf_counter() - start)
            if exc.errno != errno.EIO or len(tries) == ATTEMPTS:
                raise
            time.sleep(RETRY)
            continue
        tries.append(time.perf_counter() - start)
        return tries, target.name


def listing(path: Path) -> dict[str, Any]:
    plain, names = timed(lambda: list(path.iterdir()))
    full, _ = timed(lambda: [p.lstat() for p in path.iterdir()])
    return {"entries": len(names), "listdir": plain, "listdir_and_stat": full}


def pdf(point: Path, key: str) -> dict[str, Any]:
    path = point / "papers" / key / f"{key}.pdf"
    start = time.perf_counter()
    with path.open("rb", buffering=0) as stream:
        opened = time.perf_counter() - start
        body = b"".join(iter(lambda: stream.read(CHUNK), b""))
    return {
        "open": opened,
        "total": time.perf_counter() - start,
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
    }


def small_reads(point: Path, keys: list[str], threads: int) -> dict[str, Any]:
    names = ("metadata.json", "abstract.md")
    paths = [point / "papers" / k / f"{k}-{n}" for k in keys for n in names] * 50
    with ThreadPoolExecutor(threads) as pool:
        wall, spent = timed(
            lambda: sorted(pool.map(lambda p: timed(p.read_bytes)[0], paths))
        )
    return {
        "threads": threads,
        "reads": len(paths),
        "wall": wall,
        "p50_ms": 1000 * statistics.median(spent),
        "p95_ms": 1000 * spent[int(0.95 * (len(spent) - 1))],
    }


def sequential(root: Path) -> dict[str, Any]:
    found: dict[str, Any] = {"curl": {}, "pdf": {}, "warm_pdf": {}, "lookups": {}}
    root.mkdir()
    for ref, url in CASES.items():
        found["curl"][ref] = curl(url, root / "curl.pdf")
    with mounted(root / "mount") as (data, point, startup):
        found["startup"] = startup
        keys = {}
        for ref in CASES:
            cold, keys[ref] = resolve(point, ref)
            found["lookups"][ref] = {"cold": cold, "warm": resolve(point, ref)[0][-1]}
        paper = point / "papers" / keys["ARXIV:1706.03762"]
        found["references"] = [listing(paper / "references") for _ in range(2)]
        for ref, key in keys.items():
            found["pdf"][ref] = pdf(point, key)
            disk = data / "papers" / key / f"{key}.pdf"
            found["warm_pdf"][ref] = {
                "mount": pdf(point, key)["total"],
                "disk": timed(lambda disk=disk: slurp(disk))[0],
            }
        found["small_reads"] = [
            small_reads(point, list(keys.values()), n) for n in (1, 8)
        ]
    return found


def parallel(root: Path) -> dict[str, Any]:
    with mounted(root) as (_, point, _):
        keys = {ref: resolve(point, ref)[1] for ref in CASES}
        with ThreadPoolExecutor(len(keys)) as pool:
            wall, runs = timed(
                lambda: dict(
                    zip(keys, pool.map(lambda k: pdf(point, k), keys.values()))
                )
            )
    return {"wall": wall, "pdf": runs}


@pytest.fixture(scope="module")
def report(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    if not shutil.which("curl"):
        pytest.skip("curl is not installed")
    root = tmp_path_factory.mktemp("latency")
    found = {
        "s2_key": secret(ENV, None, Path.cwd()) is not None,
        "sequential": sequential(root / "one"),
        "parallel": parallel(root / "two"),
    }
    if out := os.environ.get("SCHOLARFS_LATENCY_REPORT"):
        Path(out).write_text(json.dumps(found, indent=1) + "\n")
    return found


def test_cold_pdfs_are_curl_bytes_with_little_overhead(report: dict[str, Any]) -> None:
    seq = report["sequential"]
    for ref in CASES:
        got, ref_curl = seq["pdf"][ref], seq["curl"][ref]
        assert got["sha256"] == ref_curl["sha256"], ref
        assert got["total"] < 2 * ref_curl["total"] + 1.0, (ref, got, ref_curl)


def test_parallel_downloads_from_different_hosts_overlap(
    report: dict[str, Any],
) -> None:
    runs = report["parallel"]["pdf"]
    assert all(
        r["sha256"] == report["sequential"]["curl"][k]["sha256"]
        for k, r in runs.items()
    )
    assert report["parallel"]["wall"] < 0.9 * sum(r["total"] for r in runs.values())


def test_warm_lookups_and_listings_send_nothing_and_are_fast(
    report: dict[str, Any],
) -> None:
    seq = report["sequential"]
    assert max(v["warm"] for v in seq["lookups"].values()) < 0.05
    warm = seq["references"][1]
    assert warm["entries"] > 10
    assert warm["listdir_and_stat"] < 0.5


def test_warm_pdf_reads_run_at_local_speed(report: dict[str, Any]) -> None:
    for ref, run in report["sequential"]["warm_pdf"].items():
        size = report["sequential"]["pdf"][ref]["bytes"]
        assert size / run["mount"] > 50e6, (ref, run)


def test_concurrent_small_reads_are_not_slower_than_serial_ones(
    report: dict[str, Any],
) -> None:
    one, eight = report["sequential"]["small_reads"]
    assert eight["wall"] < 1.5 * one["wall"], (one, eight)
