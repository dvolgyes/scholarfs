from pathlib import Path

import pytest
from diskcache_rs._diskcache_rs import PyCache

from scholarfs.net.shelf import Shelf


class Clock:
    def __init__(self) -> None:
        self.now = 1_000_000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def shelf(tmp_path: Path, clock: Clock) -> Shelf:
    return Shelf(PyCache(str(tmp_path)), lambda _: 60.0, clock=clock)


def test_a_value_answers_until_its_ttl_and_survives_a_reopen(
    tmp_path: Path, shelf: Shelf, clock: Clock
) -> None:
    shelf.put(["GET", "u", None], {"data": [1, "é"]})
    assert shelf.get(["GET", "u", None]) == {"data": [1, "é"]}
    assert shelf.get(["GET", "v", None]) is None
    again = Shelf(PyCache(str(tmp_path)), lambda _: 60.0, clock=clock)
    clock.now += 59
    assert again.get(["GET", "u", None]) == {"data": [1, "é"]}
    clock.now += 1
    assert again.get(["GET", "u", None]) is None
    assert again.disk.keys() == []


def test_the_key_ignores_dict_order_but_not_values(shelf: Shelf) -> None:
    shelf.put({"tool": "t", "arguments": {"a": 1, "b": 2}}, {"x": 1})
    assert shelf.get({"arguments": {"b": 2, "a": 1}, "tool": "t"}) == {"x": 1}
    assert shelf.get({"arguments": {"b": 2, "a": 2}, "tool": "t"}) is None


@pytest.mark.parametrize(
    "raw",
    [
        b"\x80\x04K\x01.",
        b"{not json",
        b'{"at": "now", "value": {}}',
        b'{"at": 1000000.0, "value": [1]}',
        b'{"at": 1000100.0, "value": {}}',
    ],
)
def test_an_entry_that_is_not_ours_or_from_the_future_is_dropped(
    shelf: Shelf, raw: bytes
) -> None:
    shelf.disk.set(shelf.name(["k"]), raw)
    assert shelf.get(["k"]) is None
    assert shelf.disk.keys() == []
