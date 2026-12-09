"""The Semantic Scholar API client of one mount."""

from dataclasses import replace

import httpx2

from scholarfs.net.agent import AGENT
from scholarfs.net.api import Api
from scholarfs.net.budget import Budget
from scholarfs.net.gate import Gate
from scholarfs.net.policy import Policy
from scholarfs.net.shelf import Shelf

BASE = "https://api.semanticscholar.org"
BUDGET = Budget(interval=1.0, slots=1)
ATTEMPTS = 10


def connect(
    key: str | None,
    *,
    policy: Policy = Policy(),
    transport: httpx2.BaseTransport | None = None,
    shelf: Shelf | None = None,
) -> Api:
    """Return the client for the Graph and Recommendations APIs.

    One gate covers every endpoint: one request per second. The client
    follows no redirect, so the key never reaches another host. A request
    has ``ATTEMPTS`` tries. With a key, a 429 is retried after one second,
    since the key has its own rate of one request per second. Without one,
    the pause after a 429 follows the exponential backoff, since other
    users fill the shared pool.

    Args:
        key: The API key, or ``None`` for the shared anonymous pool.
        policy: The bounds of one request; its retry fields are replaced.
        transport: A replacement transport, for recorded responses.
        shelf: The kept answers, or ``None`` to keep none.

    Returns:
        The client.
    """
    policy = replace(policy, attempts=ATTEMPTS, grow=key is None)
    headers = {"User-Agent": AGENT} | ({"x-api-key": key} if key else {})
    client = httpx2.Client(
        headers=headers,
        timeout=policy.timeout,
        follow_redirects=False,
        transport=transport,
    )
    return Api(BASE, client, Gate(BUDGET), policy=policy, shelf=shelf)
