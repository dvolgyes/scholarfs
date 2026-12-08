import json
from errno import EIO

import httpx2
import pytest

from conftest import Fake

from scholarfs.errors import FsError
from scholarfs.s2.author import author
from scholarfs.s2.collect import collect
from scholarfs.s2.document import document
from scholarfs.s2.edges import edges
from scholarfs.s2.match import match
from scholarfs.s2.papers import papers
from scholarfs.s2.recommend import recommend
from scholarfs.s2.works import works

SEARCH = "/graph/v1/paper/search"


def test_papers_batches_500_ids_and_keeps_order(fake: Fake) -> None:
    sizes: list[int] = []

    def batch(request: httpx2.Request) -> httpx2.Response:
        ids = json.loads(request.content)["ids"]
        sizes.append(len(ids))
        return httpx2.Response(
            200, json=[None if i == "x" else {"paperId": i} for i in ids]
        )

    ids = ["x", *map(str, range(500))]
    rows = papers(fake(batch), ids)
    assert sizes == [500, 1]
    assert rows[0] is None
    assert [r and r["paperId"] for r in rows[1:]] == ids[1:]


def test_papers_reads_400_as_unknown_and_refuses_short_rows(fake: Fake) -> None:
    assert papers(
        fake(lambda r: httpx2.Response(400, json={"error": "bad"})), ["a"]
    ) == [None]
    with pytest.raises(FsError):
        papers(fake(lambda r: httpx2.Response(200, json=[])), ["a"])


def test_collect_pages_to_the_limit(fake: Fake) -> None:
    asked: list[dict[str, str]] = []

    def search(request: httpx2.Request) -> httpx2.Response:
        params = dict(request.url.params)
        asked.append(params)
        offset, limit = int(params["offset"]), int(params["limit"])
        rows = [{"paperId": str(n)} for n in range(offset, offset + limit)]
        return httpx2.Response(
            200,
            json={
                "total": "5000",
                "offset": offset,
                "next": offset + limit,
                "data": rows,
            },
        )

    hits = collect(fake(search), SEARCH, {"query": "a, b"}, 150, size=100)
    assert [h["paperId"] for h in hits] == [str(n) for n in range(150)]
    assert [(a["offset"], a["limit"]) for a in asked] == [("0", "100"), ("100", "50")]
    assert asked[0]["query"] == "a, b"


def test_collect_without_limit_sends_one_request_without_paging(fake: Fake) -> None:
    asked: list[httpx2.Request] = []

    def search(request: httpx2.Request) -> httpx2.Response:
        asked.append(request)
        return httpx2.Response(
            200, json={"total": 1, "offset": 0, "data": [{"paperId": "p"}]}
        )

    assert len(collect(fake(search), SEARCH, {"query": "q"}, None, size=100)) == 1
    assert len(asked) == 1
    assert "limit" not in asked[0].url.params
    assert "offset" not in asked[0].url.params


def test_collect_stops_at_the_last_page(fake: Fake) -> None:
    reply = {"offset": 0, "data": [{"paperId": "p"}]}
    assert (
        len(
            collect(
                fake(lambda r: httpx2.Response(200, json=reply)),
                SEARCH,
                {},
                50,
                size=100,
            )
        )
        == 1
    )


def test_match_reads_404_as_no_match(fake: Fake) -> None:
    assert (
        match(
            fake(
                lambda r: httpx2.Response(404, json={"error": "Title match not found"})
            ),
            "t",
        )
        == []
    )
    found = {"data": [{"paperId": "p", "matchScore": 9.0}]}
    assert (
        match(fake(lambda r: httpx2.Response(200, json=found)), "t")[0]["paperId"]
        == "p"
    )


def test_lookups_encode_ids_and_read_404_as_absent(fake: Fake) -> None:
    paths: list[str] = []

    def missing(request: httpx2.Request) -> httpx2.Response:
        paths.append(request.url.raw_path.decode())
        return httpx2.Response(404, json={"error": "not found"})

    api = fake(missing)
    assert edges(api, "a/../b", "citations") is None
    assert works(api, "1") is None
    assert author(api, "1") is None
    assert document(api, "p") is None
    assert paths[0].startswith("/graph/v1/paper/a%2F..%2Fb/citations?")


def test_edges_reads_one_page(fake: Fake) -> None:
    body = {
        "offset": 0,
        "next": 1000,
        "data": [{"citingPaper": {"paperId": "c"}, "isInfluential": True}],
    }
    page = edges(fake(lambda r: httpx2.Response(200, json=body)), "p", "citations")
    assert page is not None
    assert (page.next, page.items[0]["citingPaper"]["paperId"]) == (1000, "c")


def test_author_needs_an_object(fake: Fake) -> None:
    with pytest.raises(FsError) as err:
        author(fake(lambda r: httpx2.Response(200, json=[])), "1")
    assert err.value.code == EIO


def test_recommend_drops_unknown_inputs_once(fake: Fake) -> None:
    bodies: list[dict[str, list[str]]] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        if request.url.path.endswith("/batch"):
            return httpx2.Response(
                200, json=[None if i == "gone" else {"paperId": i} for i in body["ids"]]
            )
        bodies.append(body)
        if "gone" in body["positivePaperIds"] + body["negativePaperIds"]:
            return httpx2.Response(404, json={"error": "Paper not found"})
        return httpx2.Response(200, json={"recommendedPapers": [{"paperId": "r"}]})

    advice = recommend(fake(answer), ["a", "gone"], ["n"], 900)
    assert advice.dropped == ("gone",)
    assert advice.papers == [{"paperId": "r"}]
    assert bodies[-1] == {"positivePaperIds": ["a"], "negativePaperIds": ["n"]}
    assert len(bodies) == 2


def test_recommend_fails_when_the_retry_fails(fake: Fake) -> None:
    def answer(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("/batch"):
            return httpx2.Response(200, json=[{"paperId": "a"}])
        return httpx2.Response(404, json={"error": "Paper not found"})

    with pytest.raises(FsError):
        recommend(fake(answer), ["a"], [], 10)


def test_author_returns_the_record(fake: Fake) -> None:
    record = {"authorId": "1", "name": "A"}
    assert author(fake(lambda r: httpx2.Response(200, json=record)), "1") == record
