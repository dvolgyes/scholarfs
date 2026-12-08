import errno
import json
import os
from typing import Any

import httpx2
import pytest

from conftest import Catalog, mcp, recorded
from scholarfs.pwc.connect import connect
from scholarfs.pwc.failure import PwcError

LIVE = pytest.mark.skipif(
    not os.environ.get("SCHOLARFS_LIVE"), reason="SCHOLARFS_LIVE unset"
)


@pytest.fixture
def catalog() -> Catalog:
    found = Catalog()
    found.answers["get_paper_info"] = lambda _: recorded("paper")
    found.answers["get_task"] = lambda _: recorded("task")
    return found


def failure(call: Any, *args: Any, **kwargs: Any) -> PwcError:
    with pytest.raises(PwcError) as caught:
        call(*args, **kwargs)
    return caught.value


def test_requests_are_self_contained_and_discovery_runs_once(catalog: Catalog) -> None:
    pwc = mcp(catalog)
    assert pwc.call("get_paper_info", {"paper": "755"})["paper"]["id"] == "755"
    pwc.call("get_task", {"task": "image-classification"})
    assert catalog.methods == [
        "server/discover",
        "tools/list",
        "tools/call",
        "tools/call",
    ]
    request = catalog.seen[2]
    assert request.url == "https://paperswithcode.co/mcp"
    assert request.headers["MCP-Protocol-Version"] == "2026-07-28"
    assert (request.headers["Mcp-Method"], request.headers["Mcp-Name"]) == (
        "tools/call",
        "get_paper_info",
    )
    assert request.headers["User-Agent"].startswith("scholarfs/")
    meta = json.loads(request.content)["params"]["_meta"]
    assert meta["io.modelcontextprotocol/protocolVersion"] == "2026-07-28"
    assert meta["io.modelcontextprotocol/clientInfo"]["name"] == "scholarfs"
    assert "Mcp-Session-Id" not in request.headers


def test_the_tool_list_follows_its_cursor(catalog: Catalog) -> None:
    catalog.split = True
    pwc = mcp(catalog)
    assert set(pwc.tools()) == set(catalog.tools)
    params = [json.loads(r.content)["params"] for r in catalog.seen[1:]]
    assert [p.get("cursor") for p in params] == [None, "c2"]


def test_discovery_runs_again_after_its_ttl(catalog: Catalog) -> None:
    now = [0.0]
    pwc = mcp(catalog, clock=lambda: now[0])
    pwc.call("get_task", {})
    now[0] = 3599.0
    pwc.call("get_task", {})
    now[0] = 3601.0
    pwc.call("get_task", {})
    assert catalog.methods.count("server/discover") == 2


def test_a_text_result_is_read_when_structured_content_is_absent(
    catalog: Catalog,
) -> None:
    text = json.dumps(recorded("method"))
    catalog.answers["get_method"] = lambda _: httpx2.Response(
        200,
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "result": {"content": [{"type": "text", "text": text}]},
        },
    )
    assert (
        mcp(catalog).call("get_method", {"method": "transformer"})["method"]["id"]
        == "2"
    )


def test_a_missing_tool_is_unsupported_and_others_still_work(catalog: Catalog) -> None:
    catalog.tools.remove("get_paper_lineage")
    pwc = mcp(catalog)
    found = failure(pwc.call, "get_paper_lineage", {"paper": "755"})
    assert found.code == errno.ENOTSUP
    assert (found.detail["stage"], found.detail["tool"]) == (
        "discovery",
        "get_paper_lineage",
    )
    assert not pwc.supports("get_paper_lineage")
    assert pwc.call("get_paper_info", {"paper": "755"})["paper"]["id"] == "755"


def test_a_gateway_refusal_is_an_access_failure_at_connect(catalog: Catalog) -> None:
    catalog.refuse = httpx2.Response(403, text="error code: 1010")
    found = failure(mcp(catalog).call, "get_task", {"task": "x"})
    assert found.code == errno.EACCES
    assert dict(found.detail) == {
        "stage": "connect",
        "method": "server/discover",
        "tool": None,
        "page": None,
        "status": None,
        "error": None,
    }


def test_a_tool_error_names_the_tool_and_the_page(catalog: Catalog) -> None:
    def broken(_: dict[str, Any]) -> httpx2.Response:
        result = {
            "isError": True,
            "content": [{"type": "text", "text": "page out of range"}],
        }
        return httpx2.Response(200, json={"jsonrpc": "2.0", "id": 1, "result": result})

    catalog.answers["list_papers"] = broken
    found = failure(mcp(catalog).call, "list_papers", {"page": 3})
    assert found.code == errno.EIO
    assert "page out of range" in found.message
    assert (found.detail["stage"], found.detail["tool"], found.detail["page"]) == (
        "call",
        "list_papers",
        3,
    )


def test_a_protocol_error_keeps_its_code_and_stage(catalog: Catalog) -> None:
    catalog.answers["get_task"] = lambda _: httpx2.Response(
        400,
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "error": {"code": -32602, "message": "bad slug"},
        },
    )
    found = failure(mcp(catalog).call, "get_task", {"task": "x"})
    assert (found.detail["stage"], found.detail["error"], found.detail["status"]) == (
        "call",
        -32602,
        400,
    )


@pytest.mark.parametrize(
    ("result", "code"),
    [
        ({"resultType": "input_required", "inputRequests": {}}, errno.ENOTSUP),
        ({"structuredContent": {"schema_version": "v2"}}, errno.EIO),
        ({"content": []}, errno.EIO),
    ],
)
def test_a_result_that_this_client_cannot_use_fails(
    catalog: Catalog, result: dict[str, Any], code: int
) -> None:
    catalog.answers["get_task"] = lambda _: httpx2.Response(
        200, json={"jsonrpc": "2.0", "id": 1, "result": result}
    )
    assert failure(mcp(catalog).call, "get_task", {}).code == code


def test_a_server_without_the_protocol_version_fails_negotiation(
    catalog: Catalog,
) -> None:
    catalog.versions = ["2025-11-25"]
    found = failure(mcp(catalog).call, "get_task", {})
    assert (found.code, found.detail["stage"]) == (errno.ENOTSUP, "negotiate")


def test_an_answer_without_json_rpc_is_a_connect_failure(catalog: Catalog) -> None:
    catalog.refuse = httpx2.Response(404, json={"detail": "Not Found"})
    found = failure(mcp(catalog).call, "get_task", {})
    assert (found.code, found.detail["stage"], found.detail["status"]) == (
        errno.EIO,
        "connect",
        404,
    )


@LIVE
def test_the_live_server_answers_a_paper_lookup() -> None:
    pwc = connect()
    found = pwc.call("get_paper_info", {"paper": "1706.03762"})
    assert (found["paper"]["id"], found["in_catalog"]) == ("755", True)
    assert {"get_benchmark", "list_papers", "read_paper"} <= set(pwc.tools())
