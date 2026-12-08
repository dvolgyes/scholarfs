"""The Semantic Scholar API client of one mount."""

import httpx2

from scholarfs.net.agent import AGENT
from scholarfs.net.api import Api
from scholarfs.net.budget import Budget
from scholarfs.net.gate import Gate
from scholarfs.net.policy import Policy
from scholarfs.net.shelf import Shelf

BASE = "https://api.semanticscholar.org"
BUDGET = Budget(interval=1.0, slots=1)


def connect(
    key: str | None,
    *,
    policy: Policy = Policy(),
    transport: httpx2.BaseTransport | None = None,
    shelf: Shelf | None = None,
) -> Api:
    """Return the client for the Graph and Recommendations APIs.

    One gate covers every endpoint: one request per second. The client
    follows no redirect, so the key never reaches another host.

    Args:
        key: The API key, or ``None`` for the shared anonymous pool.
        policy: The bounds of one request.
        transport: A replacement transport, for recorded responses.
        shelf: The kept answers, or ``None`` to keep none.

    Returns:
        The client.
    """
    headers = {"User-Agent": AGENT} | ({"x-api-key": key} if key else {})
    client = httpx2.Client(
        headers=headers,
        timeout=policy.timeout,
        follow_redirects=False,
        transport=transport,
    )
    return Api(BASE, client, Gate(BUDGET), policy=policy, shelf=shelf)
