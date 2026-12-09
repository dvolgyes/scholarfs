import gc
import importlib
import time
import tracemalloc
from collections.abc import Callable, Iterator, Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from conftest import Fake
from fs_test import POINT, RECORD, Wire, names
from scholarfs.fs.session import Session
from scholarfs.nodes.assemble import assemble
from scholarfs.nodes.held import held
from scholarfs.settings.cache import Cache
from scholarfs.settings.model import Settings
from scholarfs.state.store import Store
from scholarfs.store.keep import keep

KEYS = [f"{i:040x}" for i in range(1, 7)]
TTL = 10.0


class Library:
    """A mount of papers ``KEYS`` with a settable clock; it counts directory builds."""

    def __init__(self, root: Path, fake: Fake, limit: int) -> None:
        self.now = datetime(2026, 12, 8, 10, 0, tzinfo=UTC)
        self.store = Store(root / "data", clock=lambda: self.now)
        cache = Cache(list_cache_ttl=TTL, node_cache_bytes=limit)
        self.mount = assemble(
            self.store, fake(Wire()), Settings(cache=cache), point=Path(POINT)
        )
        self.ops = Session(
            self.mount, owner=(1000, 1000), mtime=1, invalidate=lambda _: None
        )
        keep(self.mount.layout, [RECORD | {"paperId": k} for k in KEYS])
        self.built: list[str] = []

    def counting(self, build: Callable[..., dict[str, Any]]) -> Callable[..., Any]:
        def counted(mount: Any, key: str, *, entry: bool) -> dict[str, Any]:
            self.built.append(key)
            return build(mount, key, entry=entry)

        return counted

    def close(self) -> None:
        self.mount.background.jobs.stop()
        self.mount.pdfs.close()
        self.store.close()


def opened(
    tmp_path: Path, fake: Fake, monkeypatch: pytest.MonkeyPatch, limit: int
) -> Iterator[Library]:
    lib = Library(tmp_path, fake, limit)
    module = importlib.import_module("scholarfs.nodes.held")
    monkeypatch.setattr(module, "contents", lib.counting(module.contents))
    monkeypatch.setattr(module, "time_ns", lambda: time.time_ns() + 10 * module.SETTLE)
    yield lib
    lib.close()


@pytest.fixture
def lib(
    tmp_path: Path, fake: Fake, monkeypatch: pytest.MonkeyPatch
) -> Iterator[Library]:
    yield from opened(tmp_path, fake, monkeypatch, 1 << 30)


def ls(lib: Library, key: str) -> list[str]:
    home = f"/papers/{key}"
    found = names(lib.ops, home)
    for name in found:
        lib.ops.getattr(f"{home}/{name}", None)
    return found


def test_a_listing_and_a_stat_of_each_entry_build_the_directory_once(
    lib: Library,
) -> None:
    first = ls(lib, KEYS[0])
    assert len(first) > 3
    assert ls(lib, KEYS[0]) == first
    assert lib.built == [KEYS[0]]


def test_a_kept_directory_is_built_again_after_its_age_limit(lib: Library) -> None:
    ls(lib, KEYS[0])
    lib.now += timedelta(seconds=TTL - 1)
    ls(lib, KEYS[0])
    assert lib.built == [KEYS[0]]
    lib.now += timedelta(seconds=2)
    ls(lib, KEYS[0])
    assert lib.built == [KEYS[0], KEYS[0]]


def test_the_kept_directories_stay_within_the_size_bound(
    tmp_path: Path, fake: Fake, monkeypatch: pytest.MonkeyPatch
) -> None:
    for lib in opened(tmp_path, fake, monkeypatch, 3 * 10_000):
        for key in KEYS:
            ls(lib, key)
            assert 0 < lib.mount.memory.papers.size <= 3 * 10_000
        ls(lib, KEYS[-1])
        assert lib.built == KEYS
        ls(lib, KEYS[0])
        assert lib.built == [*KEYS, KEYS[0]]


def test_a_directory_larger_than_the_bound_is_listed_but_not_kept(
    tmp_path: Path, fake: Fake, monkeypatch: pytest.MonkeyPatch
) -> None:
    for lib in opened(tmp_path, fake, monkeypatch, 100):
        first = ls(lib, KEYS[0])
        assert ls(lib, KEYS[0]) == first
        assert lib.mount.memory.papers.size == 0
        assert lib.built.count(KEYS[0]) > 2


@pytest.mark.parametrize("files", [0, 24])
def test_the_size_estimate_is_not_below_the_measured_memory(
    lib: Library, files: int
) -> None:
    for key in KEYS:
        home = lib.mount.layout.papers / key
        home.mkdir(parents=True, exist_ok=True)
        for i in range(files):
            (home / f"note{i}.md").write_bytes(b"x")

    def fill() -> list[Mapping[str, Any]]:
        lib.mount.memory.papers.cache.clear()
        return [held(lib.mount, k, entry=False) for k in KEYS]

    fill()
    estimate = lib.mount.memory.papers.size
    tracemalloc.start()
    try:
        fill()
        gc.collect()
        full = tracemalloc.take_snapshot()
        lib.mount.memory.papers.cache.clear()
        gc.collect()
        empty = tracemalloc.take_snapshot()
    finally:
        tracemalloc.stop()
    freed = -sum(s.size_diff for s in empty.compare_to(full, "filename"))
    assert freed > 0
    assert freed <= estimate <= 2.25 * freed


def test_a_change_with_equal_marks_shows_while_the_marks_are_recent(
    lib: Library, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = importlib.import_module("scholarfs.nodes.held")
    now = time.time_ns()
    monkeypatch.setattr(module, "time_ns", lambda: now)
    monkeypatch.setattr(module, "marks", lambda paths: ((1, now, now, 1),) * len(paths))
    assert "extra.md" not in ls(lib, KEYS[0])
    home = lib.mount.layout.papers / KEYS[0]
    home.mkdir(parents=True, exist_ok=True)
    (home / "extra.md").write_text("x")
    assert "extra.md" in ls(lib, KEYS[0])
