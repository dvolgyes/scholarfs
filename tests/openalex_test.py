import dataclasses
import json
import os
from collections.abc import Iterator
from errno import EIO, ENOENT
from ipaddress import IPv4Address
from pathlib import Path
from typing import Any

import httpx2
import pytest

from conftest import Fake
from fs_test import POINT, Wire, errno_of, names, slurp, stub
from pdf_test import KEY, PDF, Server
from scholarfs.fs.pdfs import Pdfs
from scholarfs.nodes.assemble import assemble
from scholarfs.openalex.connect import connect
from scholarfs.openalex.content import Content
from scholarfs.pdf.fetcher import Fetcher
from scholarfs.pdf.guarded import Guarded
from scholarfs.pdf.public import Ip
from scholarfs.settings.model import Settings
from scholarfs.settings.net import Net
from scholarfs.state.store import Store

TOKEN = "t0ken-value"
DOI = "10.1234/x.y"
WORK = "W4289274885"
LOOPBACKS = {IPv4Address("127.0.0.1"), IPv4Address("127.0.0.2")}


class Works:
    """A fake works API: one work per DOI, with or without a kept PDF."""

    def __init__(self) -> None:
        self.works: dict[str, tuple[str, bool]] = {}
        self.asked: list[tuple[str, str | None]] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.asked.append((request.url.path, request.headers.get("authorization")))
        found = self.works.get(request.url.path.removeprefix("/works/doi:"))
        if found is None:
            return httpx2.Response(404, json={"error": "not found"})
        work, pdf = found
        return httpx2.Response(
            200,
            json={
                "id": f"https://openalex.org/{work}",
                "has_content": {"pdf": pdf, "grobid_xml": False},
            },
        )


@pytest.fixture
def server() -> Iterator[Server]:
    found = Server("127.0.0.1")
    yield found
    found.close()


@pytest.fixture
def other() -> Iterator[Server]:
    found = Server("127.0.0.2")
    yield found
    found.close()


@pytest.fixture
def works() -> Works:
    return Works()


def reachable(ip: Ip) -> bool:
    return ip in LOOPBACKS


def mounted(tmp_path: Path, fake: Fake, content: Content | None) -> Iterator[Pdfs]:
    store = Store(tmp_path / "data")
    mount = assemble(store, fake(Wire()), Settings(), point=Path(POINT))
    mount.pdfs.close()
    pdfs = Fetcher(Net(), Guarded(allowed=reachable), mount.locks, content=content)
    yield Pdfs(
        dataclasses.replace(mount, pdfs=pdfs),
        owner=(1000, 1000),
        mtime=1,
        invalidate=lambda _: None,
    )
    pdfs.close()
    store.close()


@pytest.fixture
def ops(tmp_path: Path, fake: Fake, server: Server, works: Works) -> Iterator[Pdfs]:
    api = connect(TOKEN, transport=httpx2.MockTransport(works))
    content = Content(api, grant=f"Bearer {TOKEN}", door=server.base)
    yield from mounted(tmp_path, fake, content)


@pytest.fixture
def keyless(tmp_path: Path, fake: Fake) -> Iterator[Pdfs]:
    yield from mounted(tmp_path / "keyless", fake, None)


def paper(ops: Pdfs, url: str | None = None) -> str:
    record: dict[str, Any] = {
        "paperId": KEY,
        "title": "Remote",
        "externalIds": {"DOI": DOI},
    }
    if url:
        record["openAccessPdf"] = {"url": url}
    stub(ops, record)
    return f"/papers/{KEY}"


def read(ops: Pdfs, path: str) -> bytes:
    fh = ops.open(path, os.O_RDONLY)
    try:
        return ops.read(path, 1 << 20, 0, fh)
    finally:
        ops.release(path, fh)


def entry(ops: Pdfs) -> dict[str, Any]:
    text = ops.mount.layout.file(KEY, "-manifest.json").read_text()
    assert TOKEN not in text
    found: dict[str, Any] = json.loads(text)["assets"][f"{KEY}.pdf"]
    return found


def authorization(seen: list[tuple[str, dict[str, str]]]) -> list[str | None]:
    return [headers.get("Authorization") for _, headers in seen]


def test_the_content_api_gives_the_pdf_that_the_first_source_refuses(
    ops: Pdfs, server: Server, other: Server, works: Works
) -> None:
    other.routes["/a.pdf"] = (403, {}, b"")
    server.routes[f"/works/{WORK}.pdf"] = (200, {}, PDF)
    works.works[DOI] = (WORK, True)
    where = paper(ops, other.url("/a.pdf"))
    assert read(ops, f"{where}/{KEY}.pdf") == PDF
    assert [path for path, _ in other.seen] == ["/a.pdf"]
    assert authorization(other.seen) == [None]
    assert authorization(server.seen) == [f"Bearer {TOKEN}"]
    assert works.asked == [(f"/works/doi:{DOI}", f"Bearer {TOKEN}")]
    found = entry(ops)
    assert (found["origin"], found["source"]) == (
        "openalex",
        server.url(f"/works/{WORK}.pdf"),
    )
    assert found["sha256"]
    url = slurp(ops, f"{where}/{KEY}.pdf.url")[0].decode()
    assert url == f"[InternetShortcut]\nURL={other.url('/a.pdf')}\n"


def test_a_redirect_away_from_the_content_api_drops_the_key(
    ops: Pdfs, server: Server, other: Server, works: Works
) -> None:
    server.routes[f"/works/{WORK}.pdf"] = (302, {"Location": other.url("/b.pdf")}, b"")
    other.routes["/b.pdf"] = (200, {}, PDF)
    works.works[DOI] = (WORK, True)
    where = paper(ops)
    assert read(ops, f"{where}/{KEY}.pdf") == PDF
    assert authorization(server.seen) == [f"Bearer {TOKEN}"]
    assert authorization(other.seen) == [None]


def test_a_doi_alone_lists_the_pdf_only_with_a_key(
    ops: Pdfs, keyless: Pdfs, server: Server, works: Works
) -> None:
    for each in (ops, keyless):
        listed = names(each, paper(each))
        assert f"{KEY}.pdf.url" not in listed
        assert (f"{KEY}.pdf" in listed) is (each is ops)
    assert server.seen == []
    assert works.asked == []


def test_when_every_source_fails_for_good_the_pdf_is_withheld_naming_each(
    ops: Pdfs, server: Server, works: Works
) -> None:
    server.routes["/a.pdf"] = (403, {}, b"")
    works.works[DOI] = (WORK, False)
    where = paper(ops, server.url("/a.pdf"))
    assert errno_of(ops.open, f"{where}/{KEY}.pdf", os.O_RDONLY) == ENOENT
    found = entry(ops)
    assert (found["state"], found["origin"]) == ("unavailable", "openalex")
    assert "HTTP 403" in found["reason"]
    assert "content API has no PDF" in found["reason"]
    listed = names(ops, where)
    assert f"{KEY}.pdf" not in listed
    assert f"{KEY}-pdf-unavailable.md" in listed
    assert len(server.seen) == 1
    assert len(works.asked) == 1


def test_a_temporary_failure_of_one_source_keeps_the_pdf_listed(
    ops: Pdfs, server: Server, works: Works
) -> None:
    server.routes["/a.pdf"] = (503, {}, b"")
    where = paper(ops, server.url("/a.pdf"))
    assert errno_of(ops.open, f"{where}/{KEY}.pdf", os.O_RDONLY) == EIO
    assert entry(ops)["state"] == "failed"
    assert f"{KEY}.pdf" in names(ops, where)
