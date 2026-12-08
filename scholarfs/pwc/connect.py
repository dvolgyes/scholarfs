"""The Papers with Code client of one mount."""

import httpx2

from scholarfs.net.agent import AGENT
from scholarfs.net.api import Api
from scholarfs.net.budget import Budget
from scholarfs.net.gate import Gate
from scholarfs.net.policy import Policy
from scholarfs.pwc.client import Client
from scholarfs.pwc.protocol import BASE

BUDGET = Budget(interval=1.0, slots=4)


def connect(
    *, policy: Policy = Policy(), transport: httpx2.BaseTransport | None = None
) -> Client:
    """Return the MCP client: at most 60 requests a minute and four at once.

    Args:
        policy: The bounds of one request.
        transport: A replacement transport, for recorded responses.

    Returns:
        The client; it has not discovered the server yet.
    """
    client = httpx2.Client(
        headers={"User-Agent": AGENT},
        timeout=policy.timeout,
        follow_redirects=False,
        transport=transport,
    )
    return Client(Api(BASE, client, Gate(BUDGET), policy=policy))
