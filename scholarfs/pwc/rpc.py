"""One self-contained MCP ``2026-07-28`` request (D13)."""

import uuid
from errno import EIO
from typing import Any

from scholarfs.errors import FsError
from scholarfs.net.api import Api
from scholarfs.pwc.failure import PwcError
from scholarfs.pwc.protocol import ENDPOINT, META, STAGES, VERSION


def rpc(
    api: Api,
    method: str,
    params: dict[str, Any],
    *,
    urgent: bool = True,
) -> dict[str, Any]:
    """Send ``method`` and return its JSON-RPC result.

    The request carries the protocol headers and ``_meta``; there is no
    session. A failure before a JSON-RPC answer is stage ``connect``; a
    JSON-RPC error is the stage of ``method``.

    Args:
        api: The PwC client.
        method: ``server/discover``, ``tools/list`` or ``tools/call``.
        params: The parameters without ``_meta``.
        urgent: Whether a filesystem callback waits.

    Returns:
        The ``result`` object.

    Raises:
        PwcError: The errno and the stage of the failure.
    """
    tool = params.get("name") if method == "tools/call" else None
    facts: dict[str, object] = {"method": method, "tool": tool}
    facts["page"] = (params.get("arguments") or {}).get("page")
    headers = {
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": VERSION,
        "Mcp-Method": method,
    } | ({"Mcp-Name": tool} if tool else {})
    body = {
        "jsonrpc": "2.0",
        "id": uuid.uuid4().hex,
        "method": method,
        "params": params | {"_meta": dict(META)},
    }
    try:
        reply = api.call("POST", ENDPOINT, body=body, headers=headers, urgent=urgent)
    except FsError as exc:
        facts |= {"stage": "connect", "status": None, "error": None}
        raise PwcError(exc.code, exc.message, facts) from exc
    match reply.data:
        case {"result": dict() as result}:
            return result
        case {"error": {"code": code, **rest}}:
            facts |= {"stage": STAGES[method], "status": reply.status, "error": code}
            raise PwcError(
                EIO, f"{method}: {rest.get('message', 'JSON-RPC error')}", facts
            )
    facts |= {"stage": "connect", "status": reply.status, "error": None}
    raise PwcError(
        EIO, f"{method}: HTTP {reply.status} without a JSON-RPC answer", facts
    )
