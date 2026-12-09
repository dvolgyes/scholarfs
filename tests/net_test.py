import threading
import time
from email.utils import formatdate
from errno import EACCES, EIO

import httpx2
import pytest

from conftest import Fake

from scholarfs.errors import FsError
from scholarfs.net.after import after
from scholarfs.net.backoff import backoff
from scholarfs.net.budget import Budget
from scholarfs.net.flight import Flight
from scholarfs.net.gate import Gate
from scholarfs.net.policy import Policy
from scholarfs.net.reply import Reply
from scholarfs.s2.connect import connect


def test_gate_spaces_request_starts() -> None:
    gate = Gate(Budget(interval=0.05, slots=4))
    begin = time.monotonic()
    for _ in range(3):
        with gate.slot(urgent=True):
            pass
    assert time.monotonic() - begin >= 0.1


def test_gate_limits_concurrency() -> None:
    gate = Gate(Budget(slots=2))
    peak = 0
    lock = threading.Lock()

    def work() -> None:
        nonlocal peak
        with gate.slot(urgent=True):
            with lock:
                peak = max(peak, gate.busy)
            time.sleep(0.02)

    threads = [threading.Thread(target=work) for _ in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert peak == 2


def test_gate_admits_urgent_before_background() -> None:
    gate = Gate(Budget(slots=1))
    order: list[str] = []
    held = gate.slot(urgent=True)
    held.__enter__()

    def wait(name: str, *, urgent: bool) -> None:
        with gate.slot(urgent=urgent):
            order.append(name)

    late = threading.Thread(target=wait, args=("background",), kwargs={"urgent": False})
    late.start()
    time.sleep(0.02)
    first = threading.Thread(target=wait, args=("urgent",), kwargs={"urgent": True})
    first.start()
    time.sleep(0.02)
    held.__exit__(None, None, None)
    late.join()
    first.join()
    assert order == ["urgent", "background"]


def test_gate_gives_eio_at_deadline() -> None:
    gate = Gate(Budget(slots=1))
    gate.enter(urgent=True, deadline=None)
    with pytest.raises(FsError) as err:
        gate.enter(urgent=True, deadline=time.monotonic() + 0.02)
    assert err.value.code == EIO
    assert gate.urgent == 0


def test_after_reads_seconds_and_dates() -> None:
    now = 1_800_000_000.0
    assert after("7", now=now) == 7.0
    assert after(formatdate(now + 30, usegmt=True), now=now) == pytest.approx(30.0)
    assert after(formatdate(now - 30, usegmt=True), now=now) == 0.0
    assert after(None, now=now) is None
    assert after("soon", now=now) is None


def test_backoff_is_full_jitter_with_cap() -> None:
    assert backoff(1, uniform=lambda lo, hi: hi) == 1.0
    assert backoff(4, uniform=lambda lo, hi: hi) == 8.0
    assert backoff(30, uniform=lambda lo, hi: hi) == 60.0
    assert backoff(3, uniform=lambda lo, hi: lo) == 0.0


def test_flight_shares_one_call() -> None:
    flight = Flight()
    calls = 0
    gate = threading.Event()

    def work() -> int:
        nonlocal calls
        calls += 1
        gate.wait(1)
        return 42

    results: list[int] = []
    threads = [
        threading.Thread(target=lambda: results.append(flight.share("k", work)))
        for _ in range(5)
    ]
    for t in threads:
        t.start()
    time.sleep(0.05)
    gate.set()
    for t in threads:
        t.join()
    assert (calls, results) == (1, [42] * 5)
    assert flight.share("k", lambda: 7) == 7


def test_flight_shares_the_exception() -> None:
    flight = Flight()

    def fail() -> int:
        raise FsError(EIO, "down")

    with pytest.raises(FsError):
        flight.share("k", fail)
    assert not flight.running


def test_reply_needs_the_list() -> None:
    assert Reply(200, {"data": [{"a": 1}, 3]}).items() == [{"a": 1}]
    for reply in (Reply(200, {"data": {}}), Reply(404, {"data": []}), Reply(200, [1])):
        with pytest.raises(FsError):
            reply.items()
    with pytest.raises(FsError):
        Reply.parse(200, b"<html>")
    assert Reply.parse(200, b" ").data is None


def test_api_retries_after_429_and_503(fake: Fake) -> None:
    answers = iter(
        [
            httpx2.Response(429, headers={"Retry-After": "0"}),
            httpx2.Response(503),
            httpx2.Response(200, json={"data": []}),
        ]
    )
    api = fake(lambda request: next(answers))
    assert api.call("GET", "/x").status == 200
    assert api.stats["requests"] == 3
    assert api.stats["4xx"] == api.stats["5xx"] == api.stats["2xx"] == 1


@pytest.mark.parametrize("headers", [{}, {"Retry-After": "0"}])
def test_api_waits_a_second_after_a_429(headers: dict[str, str], fake: Fake) -> None:
    seen: list[float] = []

    def busy(request: httpx2.Request) -> httpx2.Response:
        seen.append(time.monotonic())
        if len(seen) == 1:
            return httpx2.Response(429, headers=headers)
        return httpx2.Response(200, json={})

    api = fake(busy)
    assert api.call("GET", "/x").status == 200
    assert seen[1] - seen[0] >= 1.0


def test_api_keeps_the_429_pause_at_the_floor_when_it_must_not_grow(
    fake: Fake,
) -> None:
    seen: list[float] = []

    def busy(request: httpx2.Request) -> httpx2.Response:
        seen.append(time.monotonic())
        return httpx2.Response(429 if len(seen) < 3 else 200, json={})

    api = fake(busy, policy=Policy(base=100.0, grow=False))
    assert api.call("GET", "/x").status == 200
    gaps = [b - a for a, b in zip(seen, seen[1:], strict=False)]
    assert all(1.0 <= gap < 1.5 for gap in gaps)


@pytest.mark.parametrize(("key", "grow"), [("secret", False), (None, True)])
def test_connect_retries_a_429_ten_times_growing_only_without_key(
    key: str | None, grow: bool
) -> None:
    api = connect(key, policy=Policy(attempts=3))
    assert (api.policy.attempts, api.policy.grow) == (10, grow)


def test_api_gives_eio_when_retries_run_out(fake: Fake) -> None:
    api = fake(
        lambda request: httpx2.Response(500), policy=Policy(attempts=3, base=0.001)
    )
    with pytest.raises(FsError) as err:
        api.call("GET", "/x")
    assert err.value.code == EIO
    assert api.stats["requests"] == 3


def test_api_stops_at_the_callback_deadline(fake: Fake) -> None:
    seen: list[float] = []

    def busy(request: httpx2.Request) -> httpx2.Response:
        seen.append(time.monotonic())
        return httpx2.Response(429, headers={"Retry-After": "5"})

    api = fake(busy, policy=Policy(timeout=0.5))
    begin = time.monotonic()
    with pytest.raises(FsError) as err:
        api.call("GET", "/x")
    assert err.value.code == EIO
    assert len(seen) == 1
    assert time.monotonic() - begin < 0.5


def test_api_retries_transport_errors(fake: Fake) -> None:
    answers = iter([httpx2.ConnectError("refused"), httpx2.Response(200, json={})])

    def flaky(request: httpx2.Request) -> httpx2.Response:
        answer = next(answers)
        if isinstance(answer, Exception):
            raise answer
        return answer

    api = fake(flaky)
    assert api.call("GET", "/x").data == {}
    assert api.stats["errors"] == 1


@pytest.mark.parametrize(("status", "code"), [(401, EACCES), (403, EACCES), (418, EIO)])
def test_api_refusals(status: int, code: int, fake: Fake) -> None:
    api = fake(lambda request: httpx2.Response(status))
    with pytest.raises(FsError) as err:
        api.call("GET", "/x")
    assert err.value.code == code


def test_api_refuses_non_json_and_oversize_bodies(fake: Fake) -> None:
    with pytest.raises(FsError):
        fake(lambda request: httpx2.Response(200, text="<html>")).call("GET", "/x")
    big = fake(
        lambda r: httpx2.Response(200, content=b"[" + b"1," * 99 + b"1]"),
        policy=Policy(max_bytes=64),
    )
    with pytest.raises(FsError) as err:
        big.call("GET", "/x")
    assert "body above" in err.value.message


def test_connect_sends_agent_and_key_and_follows_no_redirect() -> None:
    seen: list[httpx2.Request] = []

    def moved(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(302, headers={"Location": "https://elsewhere.example/"})

    api = connect("secret", transport=httpx2.MockTransport(moved))
    with pytest.raises(FsError) as err:
        api.call("GET", "/graph/v1/paper/x", params={"q": "a b"})
    assert err.value.code == EIO
    assert len(seen) == 1
    assert seen[0].headers["x-api-key"] == "secret"
    assert seen[0].headers["User-Agent"].startswith("scholarfs/")
    assert seen[0].url.host == "api.semanticscholar.org"
    assert (
        "x-api-key"
        not in connect(None, transport=httpx2.MockTransport(moved)).client.headers
    )


def test_api_keeps_the_next_link_and_reads_text_on_request(fake: Fake) -> None:
    following = "https://huggingface.co/api/models?cursor=abc"

    def answer(request: httpx2.Request) -> httpx2.Response:
        """Return Markdown with a next link."""
        return httpx2.Response(
            200, content=b"# Title\n", headers={"Link": f'<{following}>; rel="next"'}
        )

    api = fake(answer)
    reply = api.call("GET", "/papers/1.md", text=True)
    assert (reply.data, reply.more) == ("# Title\n", following)
    with pytest.raises(FsError) as caught:
        api.call("GET", "/papers/1.md")
    assert caught.value.code == EIO


def test_api_reply_without_a_link_has_no_next(fake: Fake) -> None:
    api = fake(lambda _: httpx2.Response(200, json={"id": "1"}))
    assert api.call("GET", "/x").more is None
