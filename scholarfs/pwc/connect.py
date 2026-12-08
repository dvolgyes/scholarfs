"""The Papers with Code client of one mount."""

import httpx2

from scholarfs.net.anonymous import anonymous
from scholarfs.net.budget import Budget
from scholarfs.net.policy import Policy
from scholarfs.net.shelf import Shelf
from scholarfs.pwc.client import Client
from scholarfs.pwc.protocol import BASE

BUDGET = Budget(interval=1.0, slots=4)


def connect(
    *,
    policy: Policy = Policy(),
    transport: httpx2.BaseTransport | None = None,
    shelf: Shelf | None = None,
) -> Client:
    """Return the MCP client: at most 60 requests a minute and four at once.

    Args:
        policy: The bounds of one request.
        transport: A replacement transport, for recorded responses.
        shelf: The kept tool results, or ``None`` to keep none.

    Returns:
        The client; it has not discovered the server yet.
    """
    return Client(
        anonymous(BASE, BUDGET, policy=policy, transport=transport), shelf=shelf
    )
