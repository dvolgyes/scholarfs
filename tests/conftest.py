"""Shared fixtures: an S2 client that never touches the network."""

from collections.abc import Callable

import httpx2
import pytest

from scholarfs.net.api import Api
from scholarfs.net.budget import Budget
from scholarfs.net.gate import Gate
from scholarfs.net.policy import Policy
from scholarfs.s2.connect import BASE

type Handler = Callable[[httpx2.Request], httpx2.Response]
type Fake = Callable[..., Api]


@pytest.fixture
def fake() -> Fake:
    """Return a factory of unthrottled clients whose requests go to a handler."""

    def build(handler: Handler, *, policy: Policy = Policy(base=0.001)) -> Api:
        client = httpx2.Client(transport=httpx2.MockTransport(handler))
        return Api(BASE, client, Gate(Budget(slots=8)), policy=policy)

    return build
