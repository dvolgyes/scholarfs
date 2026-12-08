from errno import EACCES, EIO
from pathlib import Path

import httpx2
import pytest
from diskcache_rs._diskcache_rs import PyCache

from conftest import Catalog, Fake, mcp
from scholarfs.errors import FsError
from scholarfs.net.policy import Policy
from scholarfs.net.shelf import Shelf
from scholarfs.pwc.failure import PwcError
from scholarfs.s2.connect import connect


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
    return Shelf(PyCache(str(tmp_path / "http")), lambda _: 100.0, clock=clock)


class Server:
    def __init__(self) -> None:
        self.seen: list[httpx2.Request] = []
        self.status = 200

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.seen.append(request)
        body = {"n": len(self.seen), "q": request.url.params.get("q")}
        link = {"Link": '<https://n.test/2>; rel="next"'}
        return httpx2.Response(self.status, json=body, headers=link)


@pytest.mark.parametrize("status", [200, 404])
def test_an_answer_is_kept_for_its_ttl(
    fake: Fake, shelf: Shelf, clock: Clock, status: int
) -> None:
    server = Server()
    server.status = status
    api = fake(server)
    api.shelf = shelf
    first = api.call("GET", "/p", params={"q": "a"})
    assert api.call("GET", "/p", params={"q": "a"}) == first
    assert (first.status, first.more) == (status, "https://n.test/2")
    assert len(server.seen) == 1
    assert api.call("GET", "/p", params={"q": "b"}).data == {"n": 2, "q": "b"}
    assert api.call("POST", "/p", params={"q": "a"}, body=[1]).data == {
        "n": 3,
        "q": "a",
    }
    assert api.call("GET", "/p", params={"q": "a"}, text=True).data != first.data
    clock.now += 100
    assert api.call("GET", "/p", params={"q": "a"}).data == {"n": 5, "q": "a"}
    assert api.stats["cached"] == 1


@pytest.mark.parametrize(("status", "errno"), [(400, None), (403, EACCES), (503, EIO)])
def test_an_error_is_not_kept(
    fake: Fake, shelf: Shelf, status: int, errno: int | None
) -> None:
    server = Server()
    server.status = status
    api = fake(server, policy=Policy(base=0.001, attempts=1))
    api.shelf = shelf
    for _ in range(2):
        if errno is None:
            api.call("GET", "/p")
        else:
            with pytest.raises(FsError) as error:
                api.call("GET", "/p")
            assert error.value.code == errno
    assert len(server.seen) == 2
    assert shelf.disk.keys() == []


def test_the_s2_key_is_in_no_entry(tmp_path: Path, shelf: Shelf) -> None:
    server = Server()
    mark = "k3y-that-must-stay-out-of-the-cache"
    api = connect(mark, transport=httpx2.MockTransport(server), shelf=shelf)
    api.call("GET", "/graph/v1/paper/x", params={"fields": "title"})
    assert server.seen[0].headers["x-api-key"] == mark
    files = [p for p in (tmp_path / "http").rglob("*") if p.is_file()]
    assert files
    assert all(mark.encode() not in p.read_bytes() for p in files)
    plain = connect(None, transport=httpx2.MockTransport(server), shelf=shelf)
    plain.call("GET", "/graph/v1/paper/x", params={"fields": "title"})
    assert len(server.seen) == 1


def test_a_tool_result_is_kept_without_discovery(shelf: Shelf, clock: Clock) -> None:
    catalog = Catalog()
    catalog.answers["get_task"] = lambda a: {"task": a["task_id"]}
    first = mcp(catalog)
    first.shelf = shelf
    assert first.call("get_task", {"task_id": "t"}) == {"task": "t"}
    sent = len(catalog.seen)
    second = mcp(catalog)
    second.shelf = shelf
    assert second.call("get_task", {"task_id": "t"}) == {"task": "t"}
    assert len(catalog.seen) == sent
    assert second.call("get_task", {"task_id": "u"}) == {"task": "u"}
    assert catalog.calls[-1] == ("get_task", {"task_id": "u"})
    clock.now += 100
    calls = len(catalog.calls)
    second.call("get_task", {"task_id": "t"})
    assert len(catalog.calls) == calls + 1


def test_a_tool_error_is_not_kept(shelf: Shelf) -> None:
    catalog = Catalog()
    client = mcp(catalog)
    client.shelf = shelf
    for _ in range(2):
        with pytest.raises(PwcError):
            client.call("get_task", {"task_id": "t"})
    assert len(catalog.calls) == 2
    assert shelf.disk.keys() == []
