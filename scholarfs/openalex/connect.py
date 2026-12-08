"""The client of the OpenAlex works API."""

import httpx2

from scholarfs.net.agent import AGENT
from scholarfs.net.api import Api
from scholarfs.net.budget import Budget
from scholarfs.net.gate import Gate
from scholarfs.net.policy import Policy
from scholarfs.net.shelf import Shelf

BASE = "https://api.openalex.org"
BUDGET = Budget(interval=0.1, slots=2)


def connect(
    key: str,
    *,
    policy: Policy = Policy(),
    transport: httpx2.BaseTransport | None = None,
    shelf: Shelf | None = None,
) -> Api:
    """Return the client of ``api.openalex.org``; the key goes in a header.

    The client follows no redirect, so the key never reaches another host,
    and the URLs that it requests or keeps never hold the key.

    Args:
        key: The API key.
        policy: The bounds of one request.
        transport: A replacement transport, for recorded responses.
        shelf: The kept answers, or ``None`` to keep none.

    Returns:
        The client.
    """
    client = httpx2.Client(
        headers={"User-Agent": AGENT, "Authorization": f"Bearer {key}"},
        timeout=policy.timeout,
        follow_redirects=False,
        transport=transport,
    )
    return Api(BASE, client, Gate(BUDGET), policy=policy, shelf=shelf)
