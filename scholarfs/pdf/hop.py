"""One request of a PDF download."""

import time
from errno import EIO
from typing import BinaryIO

import httpcore2
import httpx2

from scholarfs.errors import FsError
from scholarfs.net.agent import AGENT
from scholarfs.pdf.grants import grants
from scholarfs.pdf.length import length
from scholarfs.pdf.refusal import refusal
from scholarfs.pdf.spool import spool
from scholarfs.pdf.spooled import Spooled
from scholarfs.pdf.verdict import verdict

HEADERS = (
    (b"User-Agent", AGENT.encode()),
    (b"Accept", b"application/pdf"),
    (b"Accept-Encoding", b"identity"),
)
REDIRECTS = frozenset({301, 302, 303, 307, 308})
FAILURES = (
    httpcore2.TimeoutException,
    httpcore2.NetworkError,
    httpcore2.ProtocolError,
    httpcore2.UnsupportedProtocol,
)


def hop(
    pool: httpcore2.ConnectionPool,
    url: httpx2.URL,
    out: BinaryIO,
    *,
    limit: int,
    deadline: float,
    grant: str | None = None,
) -> Spooled | str:
    """Send one GET for ``url``; return the checked body, or the next URL of a redirect.

    The request carries no cookie or referrer, and no credential but
    ``grant``. It asks for an unencoded body, so the declared length is the
    length of the bytes.

    Args:
        pool: The connections.
        url: A URL that ``target`` accepts.
        out: The staged file.
        limit: The most bytes accepted.
        deadline: The monotonic time at which the download fails.
        grant: The ``Authorization`` value for this host, or ``None``.

    Returns:
        The body facts, or the absolute URL of a redirect.

    Raises:
        FsError: The errno of a refusal, a transfer failure or a body that is
            not the PDF.
    """
    where = httpcore2.URL(
        scheme=url.raw_scheme, host=url.raw_host, port=url.port, target=url.raw_path
    )
    timeouts = dict.fromkeys(
        ("connect", "read", "write", "pool"), max(deadline - time.monotonic(), 0.0)
    )
    try:
        with pool.stream(
            "GET",
            where,
            headers=HEADERS + grants(grant),
            extensions={"timeout": timeouts},
        ) as response:
            fields = httpx2.Headers(response.headers)
            if response.status in REDIRECTS:
                if (location := fields.get("location")) is None:
                    raise FsError(EIO, f"{url.host}: a redirect without a location")
                return str(url.join(location))
            if found := refusal(response.status, url.host):
                raise FsError(*found)
            declared = length(fields, url.host, limit)
            body = spool(
                response.iter_stream(),
                out,
                limit=limit,
                expired=lambda: time.monotonic() > deadline,
            )
    except FAILURES as exc:
        raise FsError(EIO, f"{url.host}: {type(exc).__name__}") from exc
    if found := verdict(body, declared):
        raise FsError(*found)
    return body
