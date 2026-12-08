"""The Hugging Face client of one mount."""

import httpx2

from scholarfs.net.anonymous import anonymous
from scholarfs.net.api import Api
from scholarfs.net.budget import Budget
from scholarfs.net.policy import Policy

BASE = "https://huggingface.co"
BUDGET = Budget(interval=0.5, slots=2)


def connect(
    *, policy: Policy = Policy(), transport: httpx2.BaseTransport | None = None
) -> Api:
    """Return the client for the public paper and Hub APIs: two requests at once.

    Args:
        policy: The bounds of one request.
        transport: A replacement transport, for recorded responses.

    Returns:
        The client; it sends no credential and follows no redirect.
    """
    return anonymous(BASE, BUDGET, policy=policy, transport=transport)
