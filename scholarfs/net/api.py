"""JSON requests to one provider within its budget, with retries."""

import time
from collections import Counter
from contextlib import closing
from errno import EACCES, EIO

import httpx2
from loguru import logger

from scholarfs.errors import FsError
from scholarfs.net.after import after
from scholarfs.net.backoff import backoff
from scholarfs.net.gate import Gate
from scholarfs.net.policy import Policy
from scholarfs.net.read import read
from scholarfs.net.reply import Reply
from scholarfs.net.shelf import Shelf

ANSWERS = frozenset({200, 400, 404})
REFUSALS = frozenset({401, 403})
KEPT = frozenset({200, 404})


class Api:
    """Sends the requests of one provider through its gate.

    A 2xx, 400 or 404 answer is a ``Reply``. 429, 5xx and transport errors
    are retried after ``Retry-After`` or a jittered backoff; after a 429,
    the pause is at least ``policy.floor``, and without ``policy.grow`` the
    backoff does not apply. 401 and 403
    give ``EACCES``; anything else gives ``EIO``. A log line carries the
    method and path only: never a header or a query value. With a shelf,
    a 200 or 404 answer is kept there and answers the same request again;
    its key holds the method, URL, body and reply kind, never a header.

    :ivar base: The URL that request paths extend.
    :ivar client: The HTTP client; it carries the provider's headers.
    :ivar gate: The provider's scheduler.
    :ivar policy: The bounds of one request.
    :ivar stats: Counts of requests, status classes, errors, bytes and
        answers from the shelf.
    :ivar shelf: The kept answers, or ``None`` to keep none.
    """

    base: str
    client: httpx2.Client
    gate: Gate
    policy: Policy
    stats: Counter[str]
    shelf: Shelf | None

    def __init__(
        self,
        base: str,
        client: httpx2.Client,
        gate: Gate,
        *,
        policy: Policy = Policy(),
        shelf: Shelf | None = None,
    ) -> None:
        """Bind a provider's address, client and scheduler.

        Args:
            base: The URL that request paths extend.
            client: The HTTP client; it must not follow redirects.
            gate: The provider's scheduler.
            policy: The bounds of one request.
            shelf: The kept answers, or ``None`` to keep none.
        """
        self.base = base
        self.client = client
        self.gate = gate
        self.policy = policy
        self.stats = Counter()
        self.shelf = shelf

    def call(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, str | int] | None = None,
        body: object = None,
        headers: dict[str, str] | None = None,
        urgent: bool = True,
        text: bool = False,
    ) -> Reply:
        """Send one request and return its answer.

        Args:
            method: The HTTP method.
            path: The path below ``base``, with encoded segments.
            params: The query parameters.
            body: A JSON body, or ``None``.
            headers: Headers of this request only, beside the client's.
            urgent: Whether a filesystem callback waits; such a request
                goes first and gives up after ``policy.timeout``.
            text: Whether the body is text; otherwise it must be JSON.

        Returns:
            The answer.

        Raises:
            FsError: ``EIO`` when the retries or the time run out.
        """
        request = self.client.build_request(
            method, self.base + path, params=params, json=body, headers=headers
        )
        parts = [method, str(request.url), body, text]
        if kept := self.kept(parts):
            return kept
        deadline = self.gate.clock() + self.policy.timeout if urgent else None
        for attempt in range(1, self.policy.attempts + 1):
            with self.gate.slot(urgent=urgent, deadline=deadline):
                outcome = self.send(request, attempt, text=text)
            if isinstance(outcome, Reply):
                self.keep(parts, outcome)
                return outcome
            if deadline is not None and self.gate.clock() + outcome > deadline:
                break
            self.gate.hold(outcome)
        raise FsError(EIO, f"{method} {path}: no answer after retries")

    def kept(self, parts: list[object]) -> Reply | None:
        """Return the kept answer to the request that ``parts`` describe."""
        if self.shelf is None:
            return None
        match self.shelf.get(parts):
            case {
                "status": 200 | 404 as status,
                "data": data,
                "more": str() | None as more,
            }:
                self.stats["cached"] += 1
                return Reply(status, data, more)
        return None

    def keep(self, parts: list[object], reply: Reply) -> None:
        """Keep ``reply`` for the request that ``parts`` describe, when it may be kept."""
        if self.shelf is not None and reply.status in KEPT:
            value = {"status": reply.status, "data": reply.data, "more": reply.more}
            self.shelf.put(parts, value)

    def send(
        self, request: httpx2.Request, attempt: int, *, text: bool = False
    ) -> Reply | float:
        """Send ``request`` once.

        Args:
            request: The request.
            attempt: The number of this try, from 1.
            text: Whether the body is text; otherwise it must be JSON.

        Returns:
            The answer, or the seconds to wait before a retry.

        Raises:
            FsError: ``EACCES`` for 401 and 403, ``EIO`` for another status
                or a body above ``policy.max_bytes``.
        """
        where = f"{request.method} {request.url.path}"
        self.stats["requests"] += 1
        try:
            response = self.client.send(request, stream=True)
        except httpx2.TransportError as exc:
            self.stats["errors"] += 1
            logger.warning("{}: {}", where, type(exc).__name__)
            return backoff(attempt, base=self.policy.base)
        with closing(response):
            status = response.status_code
            self.stats[f"{status // 100}xx"] += 1
            if status == 429 or status >= 500:
                logger.warning("{}: HTTP {}", where, status)
                wait = after(response.headers.get("Retry-After"), now=time.time())
                if wait is None and (status != 429 or self.policy.grow):
                    wait = backoff(attempt, base=self.policy.base)
                if status != 429:
                    return wait or 0.0
                return max(wait or 0.0, self.policy.floor)
            if status in REFUSALS:
                raise FsError(EACCES, f"{where}: HTTP {status}")
            if status not in ANSWERS:
                raise FsError(EIO, f"{where}: HTTP {status}")
            body = read(response, self.policy.max_bytes)
            more = response.links.get("next", {}).get("url")
        if body is None:
            raise FsError(EIO, f"{where}: body above {self.policy.max_bytes} bytes")
        self.stats["bytes"] += len(body)
        return (Reply.text if text else Reply.parse)(status, body, more=more)
