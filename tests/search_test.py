import json
import threading
import time
from collections.abc import Callable
from functools import partial
from datetime import UTC, datetime, timedelta
from errno import EIO, ENOENT

import httpx2
import pytest

from conftest import Fake

from scholarfs.errors import FsError
from scholarfs.net.policy import Policy
from scholarfs.search.ages import Ages
from scholarfs.search.query import Query
from scholarfs.search.run import run
from scholarfs.search.searches import Searches
from scholarfs.search.snapshot import Snapshot

AT = datetime(2026, 12, 8, 10, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("name", "text", "limit"),
    [
        ("transformers", "transformers", None),
        ("graph search, survey&limit=3", "graph search, survey", 3),
        ("  TCP%2FIP  ", "TCP/IP", None),
        ("100%25 recall&limit=1000", "100% recall", 1000),
        ("a&b", "a&b", None),
        ("%2f", "/", None),
    ],
)
def test_query_names(name: str, text: str, limit: int | None) -> None:
    query = Query.parse("search", name)
    assert (query.text, query.limit, query.name) == (text, limit, name)


@pytest.mark.parametrize(
    "name",
    [
        "",
        ".git",
        "q&limit=0",
        "q&limit=05",
        "q&limit=x",
        "q&limit=",
        "q&limit=2&limit=3",
        "q&limit=1001",
        "   &limit=3",
    ],
)
def test_names_that_are_not_queries(name: str) -> None:
    with pytest.raises(FsError) as err:
        Query.parse("search", name)
    assert err.value.code == ENOENT


def test_title_search_accepts_any_limit() -> None:
    assert Query.parse("search-title", "Attention&limit=5000").limit == 5000
    with pytest.raises(FsError):
        Query.parse("nowhere", "q")


def hits(request: httpx2.Request) -> httpx2.Response:
    rows = [
        {"paperId": "p1", "title": "One\tTitle", "year": 2020, "citationCount": 3},
        {"paperId": "p2", "title": "Two"},
    ]
    return httpx2.Response(200, json={"total": 2, "offset": 0, "data": rows})


def test_search_runs_once_and_keeps_its_snapshot(fake: Fake) -> None:
    calls: list[httpx2.Request] = []

    def count(request: httpx2.Request) -> httpx2.Response:
        calls.append(request)
        return hits(request)

    searches = Searches(partial(run, fake(count)), clock=lambda: AT)
    assert searches.peek("search", "q&limit=3").state == "pending"
    assert not calls
    snap = searches.get("search", "q&limit=3")
    searches.get("search", "q&limit=3")
    assert len(calls) == 1
    assert calls[0].url.params["query"] == "q"
    assert snap.status() == {
        "state": "ok",
        "executed_at": "2026-12-08T10:00:00Z",
        "endpoint": "/graph/v1/paper/search",
        "query": "q",
        "limit": 3,
        "count": 2,
        "warnings": [],
        "error": None,
    }
    assert (
        snap.tsv()
        == "rank\tid\tyear\tcitations\ttitle\n1\tp1\t2020\t3\tOne Title\n2\tp2\t\t\tTwo\n"
    )
    assert json.loads(json.dumps(snap.results()))["count"] == 2
    assert searches.names("search") == ["q&limit=3"]
    assert searches.peek("search", "q&limit=3") is snap


def test_concurrent_first_accesses_share_one_search(fake: Fake) -> None:
    calls = 0

    def slow(request: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        time.sleep(0.05)
        return hits(request)

    searches = Searches(partial(run, fake(slow)))
    threads = [
        threading.Thread(target=searches.get, args=("search", "q")) for _ in range(4)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert calls == 1


def test_a_caller_that_shares_after_the_search_ended_gets_its_snapshot(
    fake: Fake, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = 0

    def counted(request: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        return hits(request)

    searches = Searches(partial(run, fake(counted)))
    share = searches.flight.share
    entered, resume = threading.Event(), threading.Event()

    def late(key: object, work: Callable[[], Snapshot]) -> Snapshot:
        if not entered.is_set():
            entered.set()
            resume.wait(5)
        return share(key, work)

    monkeypatch.setattr(searches.flight, "share", late)
    caller = threading.Thread(target=searches.get, args=("search", "q"))
    caller.start()
    assert entered.wait(5)
    first = searches.get("search", "q")
    resume.set()
    caller.join(5)
    assert calls == 1
    assert searches.peek("search", "q") is first


def test_failed_search_waits_for_failure_ttl(fake: Fake) -> None:
    now = [AT]
    calls = 0

    def busy(request: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        return httpx2.Response(500) if calls == 1 else hits(request)

    searches = Searches(
        partial(run, fake(busy, policy=Policy(attempts=1))),
        ages=Ages(failed=60),
        clock=lambda: now[0],
    )
    for _ in range(2):
        with pytest.raises(FsError) as err:
            searches.get("search", "q")
        assert err.value.code == EIO
    assert calls == 1
    status = searches.peek("search", "q").status()
    assert (status["state"], status["count"]) == ("error", 0)
    assert "no answer" in status["error"]
    now[0] += timedelta(seconds=60)
    assert searches.get("search", "q").state == "ok"
    assert calls == 2


def test_a_completed_search_runs_again_after_its_age(fake: Fake) -> None:
    now = [AT]
    calls = 0

    def count(request: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        return hits(request)

    searches = Searches(
        partial(run, fake(count)), ages=Ages(done=1800), clock=lambda: now[0]
    )
    first = searches.get("search", "q")
    now[0] += timedelta(seconds=1799)
    assert searches.get("search", "q") is first
    now[0] += timedelta(seconds=1)
    again = searches.get("search", "q")
    assert (calls, again.at) == (2, now[0])


def test_a_failed_refresh_keeps_the_old_hits_until_failure_ttl(fake: Fake) -> None:
    now = [AT]
    calls = 0

    def flaky(request: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        return httpx2.Response(500) if calls == 2 else hits(request)

    searches = Searches(
        partial(run, fake(flaky, policy=Policy(attempts=1))),
        ages=Ages(failed=60, done=1800),
        clock=lambda: now[0],
    )
    first = searches.get("search", "q")
    now[0] += timedelta(seconds=1800)
    kept = searches.get("search", "q")
    assert (calls, kept.hits, kept.at, kept.state) == (2, first.hits, AT, "ok")
    now[0] += timedelta(seconds=59)
    assert searches.get("search", "q") is kept
    assert calls == 2
    now[0] += timedelta(seconds=1)
    assert searches.get("search", "q").at == now[0]
    assert calls == 3


def test_least_recent_snapshot_goes_first(fake: Fake) -> None:
    searches = Searches(partial(run, fake(hits)), size=2)
    for name in ("a", "b"):
        searches.get("search", name)
    searches.get("search", "a")
    searches.get("search", "c")
    assert searches.names("search") == ["a", "c"]


def test_title_and_author_searches(fake: Fake) -> None:
    def answer(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("/match"):
            return httpx2.Response(404, json={"error": "Title match not found"})
        assert request.url.params["limit"] == "5"
        return httpx2.Response(
            200,
            json={
                "total": 1,
                "offset": 0,
                "data": [{"authorId": "7", "name": "D. W."}],
            },
        )

    searches = Searches(partial(run, fake(answer)))
    assert searches.get("search-title", "Nothing&limit=3").hits == ()
    assert (
        searches.get("search-author", "Daniel Weld&limit=5")
        .tsv()
        .endswith("1\t7\t\t\tD. W.\n")
    )


def test_snippet_search_resolves_papers_by_corpus_id(fake: Fake) -> None:
    def answer(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("/batch"):
            ids = json.loads(request.content)["ids"]
            assert ids == ["CorpusId:11", "CorpusId:12"]
            return httpx2.Response(
                200, json=[{"paperId": "p11", "title": "Eleven"}, None]
            )
        assert request.url.params["limit"] == "3"
        data = [
            {
                "snippet": {"text": "first", "section": "Intro"},
                "score": 0.9,
                "paper": {"corpusId": 11},
            },
            {"snippet": {"text": "second"}, "score": 0.8, "paper": {"corpusId": 11}},
            {
                "snippet": {"text": "third"},
                "score": 0.7,
                "paper": {"corpusId": 12, "title": "Twelve"},
            },
        ]
        return httpx2.Response(200, json={"data": data})

    snap = Searches(partial(run, fake(answer))).get(
        "search-snippet", "contrastive learning&limit=3"
    )
    assert [(h["text"], h["paperId"], h["title"]) for h in snap.hits] == [
        ("first", "p11", "Eleven"),
        ("second", "p11", "Eleven"),
        ("third", None, "Twelve"),
    ]
