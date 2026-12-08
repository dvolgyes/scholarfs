"""Shared fixtures: S2 and PwC clients that never touch the network."""

import json
from collections.abc import Callable
from errno import EIO
from pathlib import Path
from typing import Any

import httpx2
import pytest

from scholarfs.net.agent import AGENT
from scholarfs.net.api import Api
from scholarfs.net.budget import Budget
from scholarfs.net.gate import Gate
from scholarfs.net.policy import Policy
from scholarfs.pwc.client import Client
from scholarfs.pwc.protocol import BASE as PWC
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


DATA = Path(__file__).parent / "data" / "pwc"
TOOLS = (
    "get_paper_info",
    "get_paper_evaluations",
    "read_paper",
    "list_papers",
    "get_related_papers",
    "get_paper_lineage",
    "get_task",
    "list_tasks",
    "get_method",
    "list_methods",
    "get_benchmark",
    "list_benchmarks",
)

type Answer = Callable[[dict[str, Any]], dict[str, Any] | httpx2.Response]


def once(work: Callable[..., object]) -> Callable[..., object]:
    calls = []

    def call(*args: object) -> object:
        calls.append(args)
        if len(calls) == 1:
            raise OSError(EIO, "injected")
        return work(*args)

    return call


def recorded(name: str) -> dict[str, Any]:
    found: dict[str, Any] = json.loads((DATA / f"{name}.json").read_text())
    return found


class Catalog:
    """Answers MCP requests; ``answers`` maps a tool to its result."""

    def __init__(self) -> None:
        self.seen: list[httpx2.Request] = []
        self.tools = list(TOOLS)
        self.versions = ["2026-07-28"]
        self.answers: dict[str, Answer] = {}
        self.refuse: httpx2.Response | None = None
        self.split = False

    @property
    def calls(self) -> list[tuple[str, dict[str, Any]]]:
        out = []
        for request in self.seen:
            body = json.loads(request.content)
            if body["method"] == "tools/call":
                out.append((body["params"]["name"], body["params"]["arguments"]))
        return out

    @property
    def methods(self) -> list[str]:
        return [json.loads(r.content)["method"] for r in self.seen]

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.seen.append(request)
        if self.refuse is not None:
            return self.refuse
        body = json.loads(request.content)
        method, params = body["method"], body["params"]
        if method == "server/discover":
            return self.reply(
                body, {"supportedVersions": self.versions, "ttlMs": 3_600_000}
            )
        if method == "tools/list":
            tools = [{"name": t} for t in self.tools]
            if self.split and "cursor" not in params:
                return self.reply(body, {"tools": tools[:2], "nextCursor": "c2"})
            return self.reply(body, {"tools": tools[2:] if self.split else tools})
        answer = self.answers.get(params["name"])
        if answer is None:
            return self.reply(
                body, {"isError": True, "content": [{"type": "text", "text": "no"}]}
            )
        found = answer(params["arguments"])
        if isinstance(found, httpx2.Response):
            return found
        content = [{"type": "text", "text": json.dumps(found)}]
        return self.reply(body, {"structuredContent": found, "content": content})

    @staticmethod
    def reply(body: dict[str, Any], result: dict[str, Any]) -> httpx2.Response:
        return httpx2.Response(
            200, json={"jsonrpc": "2.0", "id": body["id"], "result": result}
        )


def mcp(catalog: Catalog, *, clock: Callable[[], float] | None = None) -> Client:
    """Return an unthrottled MCP client whose requests go to ``catalog``."""
    gate = (
        Gate(Budget(slots=8)) if clock is None else Gate(Budget(slots=8), clock=clock)
    )
    http = httpx2.Client(
        headers={"User-Agent": AGENT}, transport=httpx2.MockTransport(catalog)
    )
    return Client(Api(PWC, http, gate, policy=Policy(base=0.001, attempts=2)))
