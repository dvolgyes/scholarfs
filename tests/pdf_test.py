import dataclasses
import hashlib
import io
import json
import os
import threading
import time
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from errno import EACCES, EFBIG, EIO, ENOENT, EROFS
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import IPv4Address, ip_address
from pathlib import Path
from typing import Any

import pytest

from conftest import Fake
from fs_test import POINT, Wire, errno_of, label, names, slurp, stub
from scholarfs.errors import FsError
from scholarfs.fs.pdfs import Pdfs
from scholarfs.nodes.assemble import assemble
from scholarfs.nodes.remote import Remote
from scholarfs.pdf.failures import Failures
from scholarfs.pdf.fetcher import Fetcher
from scholarfs.pdf.guarded import Guarded
from scholarfs.pdf.hosts import Hosts
from scholarfs.pdf.public import Ip, public
from scholarfs.pdf.source import source
from scholarfs.pdf.target import target
from scholarfs.settings.model import Settings
from scholarfs.settings.net import Net, PdfFetch
from scholarfs.state.store import Store
from scholarfs.store.layout import Layout
from scholarfs.store.locks import Locks
from scholarfs.store.version import version

KEY = "d" * 40
PDF = b"%PDF-1.7\n" + b"x" * 4000 + b"\n%%EOF\n"
HOME = IPv4Address("127.0.0.1")

type Route = tuple[int, dict[str, str], bytes]


class Server:
    """A loopback HTTP server that answers fixed routes and records requests."""

    def __init__(self, host: str) -> None:
        self.routes: dict[str, Route] = {}
        self.seen: list[tuple[str, dict[str, str]]] = []
        self.delay = 0.0
        owner = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def do_GET(self) -> None:
                owner.seen.append((self.path, dict(self.headers)))
                time.sleep(owner.delay)
                status, headers, body = owner.routes.get(self.path, (404, {}, b""))
                self.send_response(status)
                headers = {"Content-Length": str(len(body))} | headers
                for name, value in headers.items():
                    if value:
                        self.send_header(name, value)
                self.end_headers()
                self.wfile.write(body)
                self.close_connection = True

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                del format, args

        self.http = ThreadingHTTPServer((host, 0), Handler)
        self.base = f"http://{host}:{self.http.server_address[1]}"
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def url(self, path: str) -> str:
        return self.base + path

    def close(self) -> None:
        self.http.shutdown()
        self.http.server_close()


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


def home(ip: Ip) -> bool:
    return ip == HOME


def fetcher(net: Net | None = None) -> Fetcher:
    """Return a fetcher that may reach 127.0.0.1 and nothing else."""
    return Fetcher(net or Net(), Guarded(allowed=home), Locks())


def remote(url: str) -> Remote:
    return Remote(KEY, (("semantic-scholar", url),), f"/papers/{KEY}/{KEY}.pdf")


def code(error: pytest.ExceptionInfo[FsError]) -> int:
    return error.value.code


@pytest.mark.parametrize(
    ("text", "allowed"),
    [
        ("8.8.8.8", True),
        ("2606:4700::1111", True),
        ("::ffff:8.8.8.8", True),
        ("127.0.0.1", False),
        ("10.1.2.3", False),
        ("169.254.169.254", False),
        ("100.64.0.1", False),
        ("0.0.0.0", False),
        ("224.0.0.1", False),
        ("::1", False),
        ("fe80::1", False),
        ("fc00::1", False),
        ("ff02::1", False),
        ("::ffff:127.0.0.1", False),
        ("2002:a00:1::", False),
        ("64:ff9b::a00:1", False),
        ("64:ff9b::808:808", True),
    ],
)
def test_only_global_unicast_addresses_are_public(text: str, *, allowed: bool) -> None:
    assert public(ip_address(text)) is allowed


@pytest.mark.parametrize(
    "text",
    [
        "ftp://example.org/a.pdf",
        "file:///etc/passwd",
        "https://reader@example.org/a.pdf",
        "https:///a.pdf",
        "/relative.pdf",
        "http://[::1",
    ],
)
def test_policy_refuses_other_schemes_credentials_and_bad_urls(text: str) -> None:
    assert target(text) is None


def test_source_prefers_open_access_then_arxiv() -> None:
    oa = {"openAccessPdf": {"url": "https://example.org/a.pdf"}}
    arxiv = {"externalIds": {"ArXiv": "2101.00001v2"}}
    assert source(oa | arxiv) == ("semantic-scholar", "https://example.org/a.pdf")
    empty = {"openAccessPdf": {"url": "", "disclaimer": "closed"}}
    assert source(empty | arxiv) == ("arxiv", "https://arxiv.org/pdf/2101.00001v2")
    assert source({"externalIds": {"ArXiv": "../../x"}}) is None
    assert source({"openAccessPdf": None}) is None


def test_the_default_policy_sends_nothing_to_loopback(server: Server) -> None:
    server.routes["/a.pdf"] = (200, {}, PDF)
    pdfs = Fetcher(Net(), Guarded(), Locks())
    with pytest.raises(FsError) as error:
        pdfs.download(server.url("/a.pdf"), io.BytesIO())
    assert code(error) == EACCES
    assert "not a public address" in error.value.message
    assert server.seen == []


def test_a_redirect_to_a_refused_address_sends_nothing_there(
    server: Server, other: Server
) -> None:
    other.routes["/a.pdf"] = (200, {}, PDF)
    server.routes["/go"] = (302, {"Location": other.url("/a.pdf")}, b"")
    with pytest.raises(FsError) as error:
        fetcher().download(server.url("/go"), io.BytesIO())
    assert code(error) == EACCES
    assert [path for path, _ in server.seen] == ["/go"]
    assert other.seen == []


def test_a_redirect_to_another_scheme_is_refused(server: Server) -> None:
    server.routes["/go"] = (302, {"Location": "file:///etc/passwd"}, b"")
    with pytest.raises(FsError) as error:
        fetcher().download(server.url("/go"), io.BytesIO())
    assert code(error) == EACCES


def test_a_fetch_saves_the_checked_pdf_and_records_it(
    tmp_path: Path, server: Server
) -> None:
    server.routes["/go"] = (301, {"Location": "/a.pdf"}, b"")
    server.routes["/a.pdf"] = (200, {}, PDF)
    layout = Layout(tmp_path)
    file = fetcher().get(layout, remote(server.url("/go")))
    assert file == layout.file(KEY, ".pdf")
    assert file.read_bytes() == PDF
    assert list(layout.staging.iterdir()) == []
    entry = json.loads(layout.file(KEY, "-manifest.json").read_text())["assets"]
    assert entry[f"{KEY}.pdf"]["state"] == "ok"
    assert entry[f"{KEY}.pdf"]["size_bytes"] == len(PDF)
    assert entry[f"{KEY}.pdf"]["source"] == server.url("/go")
    headers = {k.lower(): v for k, v in server.seen[-1][1].items()}
    assert "cookie" not in headers
    assert "authorization" not in headers
    assert headers["accept-encoding"] == "identity"


@pytest.mark.parametrize(
    ("route", "errno", "net"),
    [
        ((200, {"Content-Type": "text/html"}, b"<html>log in</html>"), EACCES, Net()),
        ((200, {}, PDF[:-7]), EIO, Net()),
        ((200, {"Content-Length": str(len(PDF) + 9)}, PDF), EIO, Net()),
        ((200, {}, PDF), EFBIG, Net(pdf_max_bytes=1000)),
        ((200, {"Content-Length": ""}, PDF), EFBIG, Net(pdf_max_bytes=1000)),
        ((200, {"Content-Encoding": "gzip"}, PDF), EIO, Net()),
        ((401, {}, b""), EACCES, Net()),
        ((403, {}, b""), EACCES, Net()),
        ((500, {}, b""), EIO, Net()),
        ((302, {}, b""), EIO, Net()),
        ((410, {}, b""), ENOENT, Net()),
    ],
)
def test_a_body_that_is_not_the_whole_pdf_is_not_installed(
    tmp_path: Path, server: Server, route: Route, errno: int, net: Net
) -> None:
    server.routes["/a.pdf"] = route
    layout = Layout(tmp_path)
    with pytest.raises(FsError) as error:
        fetcher(net).get(layout, remote(server.url("/a.pdf")))
    assert code(error) == errno
    assert not layout.file(KEY, ".pdf").exists()
    assert list(layout.staging.iterdir()) == []
    entry = json.loads(layout.file(KEY, "-manifest.json").read_text())["assets"]
    lasting = errno in {ENOENT, EACCES}
    assert entry[f"{KEY}.pdf"]["state"] == ("unavailable" if lasting else "failed")
    assert entry[f"{KEY}.pdf"]["sha256"] is None


def test_redirects_stop_after_five(server: Server) -> None:
    for hop in range(7):
        server.routes[f"/{hop}"] = (302, {"Location": f"/{hop + 1}"}, b"")
    with pytest.raises(FsError) as error:
        fetcher().download(server.url("/0"), io.BytesIO())
    assert code(error) == EIO
    assert len(server.seen) == 6


def test_a_slow_host_fails_at_pdf_timeout(server: Server) -> None:
    server.routes["/a.pdf"] = (200, {}, PDF)
    server.delay = 2.0
    began = time.monotonic()
    with pytest.raises(FsError) as error:
        fetcher(Net(pdf_timeout=0.3)).download(server.url("/a.pdf"), io.BytesIO())
    assert code(error) == EIO
    assert time.monotonic() - began < 1.5


def test_a_failure_answers_again_without_a_request_until_its_ttl(
    tmp_path: Path, server: Server
) -> None:
    server.routes["/a.pdf"] = (500, {}, b"")
    layout = Layout(tmp_path)
    pdfs = fetcher()
    now = [0.0]
    pdfs.failures = Failures(60.0, clock=lambda: now[0])
    for _ in range(2):
        with pytest.raises(FsError) as error:
            pdfs.get(layout, remote(server.url("/a.pdf")))
        assert code(error) == EIO
    assert len(server.seen) == 1
    now[0] = 61.0
    server.routes["/a.pdf"] = (200, {}, PDF)
    assert pdfs.get(layout, remote(server.url("/a.pdf"))).read_bytes() == PDF
    assert len(server.seen) == 2


def test_concurrent_opens_share_one_download(tmp_path: Path, server: Server) -> None:
    server.routes["/a.pdf"] = (200, {}, PDF)
    server.delay = 0.3
    layout = Layout(tmp_path)
    pdfs = fetcher()
    found: list[Path] = []
    threads = [
        threading.Thread(
            target=lambda: found.append(pdfs.get(layout, remote(server.url("/a.pdf"))))
        )
        for _ in range(4)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(found) == 4
    assert len(server.seen) == 1


@pytest.mark.parametrize(
    ("route", "mine", "kept"),
    [
        ((200, {}, PDF), b"mine", True),
        ((200, {}, PDF), PDF, False),
        ((404, {}, b""), b"mine", False),
    ],
)
def test_a_copy_the_reader_selects_during_a_download_stays(
    tmp_path: Path, server: Server, route: Route, mine: bytes, kept: bool
) -> None:
    server.routes["/a.pdf"] = route
    server.delay = 0.3
    layout = Layout(tmp_path)
    pdfs = fetcher()
    found: list[object] = []

    def run() -> None:
        try:
            found.append(pdfs.get(layout, remote(server.url("/a.pdf"))))
        except FsError as error:
            found.append(error.code)

    thread = threading.Thread(target=run)
    thread.start()
    while not server.seen:
        time.sleep(0.01)
    final = layout.file(KEY, ".pdf")
    final.parent.mkdir(parents=True)
    with pdfs.locks[KEY]:
        final.write_bytes(mine)
    thread.join()
    assert found == ([final] if route[0] == 200 else [ENOENT])
    assert final.read_bytes() == mine
    assert list(layout.staging.iterdir()) == []
    edition = version(final, hashlib.sha256(PDF).hexdigest())
    index = layout.file(KEY, "-manifest.json")
    assert edition.exists() is kept
    assert index.exists() is kept
    if kept:
        assert edition.read_bytes() == PDF
        assets = json.loads(index.read_bytes())["assets"]
        assert list(assets) == [f"versions/{edition.name}"]
        record = assets[f"versions/{edition.name}"]
        assert (record["source"], record["sha256"]) == (
            server.url("/a.pdf"),
            hashlib.sha256(PDF).hexdigest(),
        )


@pytest.fixture
def calls() -> list[str]:
    return []


@pytest.fixture
def ops(tmp_path: Path, fake: Fake, calls: list[str]) -> Iterator[Pdfs]:
    store = Store(tmp_path / "data")
    mount = assemble(store, fake(Wire()), Settings(), point=Path(POINT))
    mount.pdfs.close()
    yield Pdfs(
        dataclasses.replace(
            mount, pdfs=Fetcher(Net(), Guarded(allowed=home), mount.locks)
        ),
        owner=(1000, 1000),
        mtime=1,
        invalidate=calls.append,
    )
    store.close()


def with_policy(ops: Pdfs, policy: PdfFetch) -> None:
    settings = dataclasses.replace(
        ops.mount.settings,
        net=dataclasses.replace(ops.mount.settings.net, pdf_fetch=policy),
    )
    ops.mount = dataclasses.replace(ops.mount, settings=settings)


def paper(ops: Pdfs, url: str) -> str:
    stub(ops, {"paperId": KEY, "title": "Remote", "openAccessPdf": {"url": url}})
    return f"/papers/{KEY}"


def test_a_remote_pdf_reads_as_empty_until_its_first_open(
    ops: Pdfs, server: Server, calls: list[str]
) -> None:
    server.routes["/a.pdf"] = (200, {}, PDF)
    where = paper(ops, server.url("/a.pdf"))
    path = f"{where}/{KEY}.pdf"
    assert f"{KEY}.pdf" in names(ops, where)
    assert ops.getattr(path, None)["st_size"] == 0
    assert errno_of(ops.open, path, os.O_WRONLY) == EROFS
    assert server.seen == []
    fh = ops.open(path, os.O_RDONLY)
    assert ops.direct(fh)
    assert ops.read(path, 1 << 20, 0, fh) == PDF
    ops.release(path, fh)
    assert calls == [path]
    assert ops.getattr(path, None)["st_size"] == len(PDF)
    assert len(server.seen) == 1


def test_a_failed_open_reports_its_errno(ops: Pdfs, server: Server) -> None:
    server.routes["/a.pdf"] = (200, {}, b"<html>log in</html>")
    path = f"{paper(ops, server.url('/a.pdf'))}/{KEY}.pdf"
    assert errno_of(ops.open, path, os.O_RDONLY) == EACCES


def test_a_gone_pdf_is_no_longer_listed(ops: Pdfs, server: Server) -> None:
    where = paper(ops, server.url("/a.pdf"))
    assert errno_of(ops.open, f"{where}/{KEY}.pdf", os.O_RDONLY) == ENOENT
    assert f"{KEY}.pdf" not in names(ops, where)
    paper(ops, server.url("/new.pdf"))
    assert f"{KEY}.pdf" in names(ops, where)


def note(ops: Pdfs, where: str) -> str:
    return slurp(ops, f"{where}/{KEY}-pdf-unavailable.md")[0].decode()


@pytest.mark.parametrize(
    ("route", "reason"),
    [((403, {}, b""), "HTTP 403"), ((200, {}, b"<html>wait</html>"), "not a PDF")],
)
def test_a_refused_pdf_is_hidden_with_its_reason_until_the_retry_time(
    ops: Pdfs, server: Server, route: Route, reason: str
) -> None:
    server.routes["/a.pdf"] = route
    url = server.url("/a.pdf")
    where = paper(ops, url)
    assert errno_of(ops.open, f"{where}/{KEY}.pdf", os.O_RDONLY) == EACCES
    listed = names(ops, where)
    assert f"{KEY}.pdf" not in listed
    assert {f"{KEY}.pdf.url", f"{KEY}-pdf-unavailable.md"} <= set(listed)
    assert reason in note(ops, where)
    assert url in note(ops, where)
    retry = ops.mount.settings.net.pdf_retry
    ops.mount.store.clock = lambda: datetime.now(UTC) + timedelta(seconds=retry + 60)
    listed = names(ops, where)
    assert f"{KEY}.pdf" in listed
    assert f"{KEY}-pdf-unavailable.md" not in listed
    assert len(server.seen) == 1


def test_a_temporary_failure_keeps_the_pdf_listed(ops: Pdfs, server: Server) -> None:
    server.routes["/a.pdf"] = (500, {}, b"")
    where = paper(ops, server.url("/a.pdf"))
    assert errno_of(ops.open, f"{where}/{KEY}.pdf", os.O_RDONLY) == EIO
    listed = names(ops, where)
    assert f"{KEY}.pdf" in listed
    assert f"{KEY}-pdf-unavailable.md" not in listed


def test_the_url_file_names_the_pdf_url_whatever_pdf_fetch_says(
    ops: Pdfs, server: Server
) -> None:
    url = server.url("/a.pdf")
    where = paper(ops, url)
    with_policy(ops, PdfFetch.NEVER)
    assert f"{KEY}.pdf" not in names(ops, where)
    found = slurp(ops, f"{where}/{KEY}.pdf.url")[0]
    assert found == f"[InternetShortcut]\nURL={url}\n".encode()
    stub(ops, {"paperId": KEY, "title": "Remote"})
    assert f"{KEY}.pdf.url" not in names(ops, where)
    assert server.seen == []


def test_pdf_fetch_decides_which_remote_pdfs_are_listed(
    ops: Pdfs, server: Server
) -> None:
    where = paper(ops, server.url("/a.pdf"))
    with_policy(ops, PdfFetch.NEVER)
    assert f"{KEY}.pdf" not in names(ops, where)
    with_policy(ops, PdfFetch.POSITIVE)
    assert f"{KEY}.pdf" not in names(ops, where)
    label(ops, KEY, "negative")
    assert f"{KEY}.pdf" not in names(ops, where)
    label(ops, KEY, "positive", name="graphs")
    assert f"{KEY}.pdf" in names(ops, where)
    assert server.seen == []


def test_the_guard_tries_each_checked_address_in_turn(server: Server) -> None:
    server.routes["/a.pdf"] = (200, {}, PDF)
    port = int(server.base.rsplit(":", 1)[1])
    closed = IPv4Address("127.0.0.3")
    order: list[Ip] = [closed, HOME]
    guard = Guarded(allowed=lambda ip: ip.is_loopback, resolve=lambda *_: order)
    pdfs = Fetcher(Net(), guard, Locks())
    assert pdfs.download(f"http://papers.test:{port}/a.pdf", io.BytesIO()).size == len(
        PDF
    )
    order.remove(HOME)
    with pytest.raises(FsError) as error:
        pdfs.download(f"http://other.test:{port}/a.pdf", io.BytesIO())
    assert code(error) == EIO


def test_the_guard_refuses_a_name_that_does_not_resolve_or_has_no_address() -> None:
    def fail(host: str, port: int) -> list[Ip]:
        raise OSError(host, port)

    for resolve, errno in [(fail, EIO), (lambda *_: [], EACCES)]:
        with pytest.raises(FsError) as error:
            Guarded(resolve=resolve).connect_tcp("papers.test", 80)
        assert code(error) == errno


def test_arxiv_hosts_get_one_request_per_three_seconds() -> None:
    hosts = Hosts()
    assert hosts.gate("export.arxiv.org").budget.interval == 3.0
    assert hosts.gate("arxiv.org") is hosts.gate("arxiv.org")
    assert hosts.gate("example.org").budget.interval == 0.0


def test_the_guard_refuses_local_sockets() -> None:
    with pytest.raises(FsError) as error:
        Guarded().connect_unix_socket("/run/docker.sock")
    assert code(error) == EACCES
