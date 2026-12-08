"""The download of remote-only PDFs at their first open (D5, D18)."""

import contextlib
import os
import tempfile
import time
from datetime import UTC, datetime
from errno import EACCES, EIO, ENOENT
from functools import partial
from pathlib import Path
from typing import BinaryIO

import httpcore2
import httpx2
from loguru import logger

from scholarfs.disk.exists import exists
from scholarfs.disk.sync import sync
from scholarfs.errors import FsError
from scholarfs.net.flight import Flight
from scholarfs.nodes.remote import Remote
from scholarfs.openalex.content import Content
from scholarfs.pdf.failures import Failures
from scholarfs.pdf.hop import hop
from scholarfs.pdf.hosts import Hosts
from scholarfs.pdf.sources import OPENALEX
from scholarfs.pdf.spooled import Spooled
from scholarfs.pdf.target import target
from scholarfs.settings.net import Net
from scholarfs.stamp import stamp
from scholarfs.store.alternate import alternate
from scholarfs.store.asset import Asset
from scholarfs.store.layout import Layout
from scholarfs.store.locks import Locks
from scholarfs.store.note import note

HOPS = 5
PDF = "application/pdf"
LASTING = frozenset({ENOENT, EACCES})


class Fetcher:
    """Saves a listed PDF that is not local when it is first opened.

    Concurrent opens of one paper share a download. The bytes go to
    ``.staging``, and only a checked PDF moves into the paper directory. A
    failure answers every open at once until ``failure_ttl`` passes, and the
    manifest records it under the last source.

    :ivar net: The PDF bounds.
    :ivar pool: The connections; their backend enforces the address policy.
    :ivar hosts: The scheduler of each host.
    :ivar flight: Shares one download among concurrent opens.
    :ivar failures: The recent failure of each paper.
    :ivar locks: Serialize the updates of each paper with the reader's.
    :ivar content: The OpenAlex content API, or ``None`` without a key.
    """

    net: Net
    pool: httpcore2.ConnectionPool
    hosts: Hosts
    flight: Flight
    failures: Failures
    locks: Locks
    content: Content | None

    def __init__(
        self,
        net: Net,
        backend: httpcore2.NetworkBackend,
        locks: Locks,
        *,
        content: Content | None = None,
    ) -> None:
        """Create an idle fetcher.

        Args:
            net: The PDF bounds.
            backend: Opens the connections; it must enforce the address policy.
            locks: The per-paper locks of the mount.
            content: The OpenAlex content API, or ``None`` to leave it out.
        """
        self.net = net
        self.pool = httpcore2.ConnectionPool(
            ssl_context=httpx2.create_ssl_context(), network_backend=backend
        )
        self.hosts = Hosts()
        self.flight = Flight()
        self.failures = Failures(net.failure_ttl)
        self.locks = locks
        self.content = content

    def get(self, layout: Layout, remote: Remote) -> Path:
        """Return the local PDF of ``remote``, downloaded first when absent.

        Args:
            layout: The library paths.
            remote: The listed PDF.

        Returns:
            The file in the paper directory.

        Raises:
            FsError: The errno of the failure, at once while it is recent.
        """
        if recent := self.failures.check(remote.key):
            raise FsError(*recent)
        try:
            return self.flight.share(remote.key, partial(self.load, layout, remote))
        except FsError as exc:
            self.failures.add(remote.key, exc)
            state = "unavailable" if exc.code in LASTING else "failed"
            asset = Asset(*remote.sources[-1], stamp(datetime.now(UTC)), PDF)
            with self.locks[remote.key]:
                if not exists(layout.file(remote.key, ".pdf")):
                    note(
                        layout,
                        remote.key,
                        f"{remote.key}.pdf",
                        asset.failure(state, exc.message),
                    )
            raise

    def load(self, layout: Layout, remote: Remote) -> Path:
        """Return the PDF of the first source of ``remote`` that gives one.

        Each source is tried in turn. When all fail, the error is the first
        that is not lasting, else the last; its message names each failure.

        Args:
            layout: The library paths.
            remote: The listed PDF.

        Returns:
            The file in the paper directory.

        Raises:
            FsError: The chosen error, when no source gives the PDF.
        """
        errors: list[FsError] = []
        for origin, url in remote.sources:
            try:
                return self.save(layout, remote.key, origin, self.locate(origin, url))
            except FsError as exc:
                errors.append(exc)
        code = next((e.code for e in errors if e.code not in LASTING), errors[-1].code)
        raise FsError(code, "; ".join(e.message for e in errors))

    def locate(self, origin: str, url: str) -> str:
        """Return the PDF URL of a source; an OpenAlex work gives its content URL.

        Args:
            origin: The provider of ``url``.
            url: The listed source.

        Returns:
            The URL to download.

        Raises:
            FsError: ``ENOENT`` when OpenAlex keeps no PDF of the work.
        """
        if origin != OPENALEX or self.content is None:
            return url
        if found := self.content.locate(url):
            return found
        raise FsError(ENOENT, "api.openalex.org: the content API has no PDF")

    def save(self, layout: Layout, key: str, origin: str, url: str) -> Path:
        """Download, check and install the PDF of ``key`` from ``url``.

        A copy that the reader selected during the download stays. A
        download with other bytes is kept in ``versions/``; equal bytes are
        discarded.

        Args:
            layout: The library paths.
            key: The canonical paper ID.
            origin: The provider of ``url``.
            url: The PDF URL; the manifest records it.

        Returns:
            The file in the paper directory.
        """
        final = layout.file(key, ".pdf")
        layout.staging.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(dir=layout.staging, prefix=f"{key}.")
        staged = Path(name)
        with contextlib.ExitStack() as undo:
            undo.callback(staged.unlink, missing_ok=True)
            with os.fdopen(fd, "wb") as out:
                body = self.download(url, out)
                out.flush()
                os.fsync(out.fileno())
            asset = Asset(origin, url, stamp(datetime.now(UTC)), PDF)
            record = asset.entry(body.size, body.digest)
            with self.locks[key]:
                if exists(final):
                    alternate(layout, final, staged, record)
                    return final
                final.parent.mkdir(parents=True, exist_ok=True)
                staged.replace(final)
                sync(final.parent)
                note(layout, key, final.name, record)
        logger.info("saved the PDF of {}: {} bytes", key, body.size)
        return final

    def download(self, url: str, out: BinaryIO) -> Spooled:
        """Fetch ``url`` into ``out``, following at most five redirects.

        Each hop must pass ``target`` and holds the gate of its host. Only a
        hop to the content API carries its key.

        Args:
            url: The recorded PDF URL.
            out: The staged file.

        Returns:
            The facts of the checked body.

        Raises:
            FsError: ``EACCES`` for a URL that policy refuses; ``EIO`` after
                too many redirects; the errno of a failed hop.
        """
        deadline = time.monotonic() + self.net.pdf_timeout
        for _ in range(HOPS + 1):
            where = target(url)
            if where is None:
                raise FsError(EACCES, "a PDF URL that policy refuses")
            gate = self.hosts.gate(where.host)
            with gate.slot(urgent=True, deadline=deadline):
                found = hop(
                    self.pool,
                    where,
                    out,
                    limit=self.net.pdf_max_bytes,
                    deadline=deadline,
                    grant=self.grant(where),
                )
            if isinstance(found, Spooled):
                return found
            url = found
        raise FsError(EIO, f"more than {HOPS} redirects")

    def grant(self, url: httpx2.URL) -> str | None:
        """Return the ``Authorization`` value that a hop to ``url`` carries."""
        if self.content is not None and self.content.serves(url):
            return self.content.grant
        return None

    def close(self) -> None:
        """Close the connections."""
        self.pool.close()
