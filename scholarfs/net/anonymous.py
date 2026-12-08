"""A client for a public API that needs no credential."""

import httpx2

from scholarfs.net.agent import AGENT
from scholarfs.net.api import Api
from scholarfs.net.budget import Budget
from scholarfs.net.gate import Gate
from scholarfs.net.policy import Policy


def anonymous(
    base: str, budget: Budget, *, policy: Policy, transport: httpx2.BaseTransport | None
) -> Api:
    """Return a client of ``base`` that sends no credential and follows no redirect.

    Args:
        base: The URL that request paths extend.
        budget: The request rate and concurrency.
        policy: The bounds of one request.
        transport: A replacement transport, for recorded responses.

    Returns:
        The client.
    """
    client = httpx2.Client(
        headers={"User-Agent": AGENT},
        timeout=policy.timeout,
        follow_redirects=False,
        transport=transport,
    )
    return Api(base, client, Gate(budget), policy=policy)
