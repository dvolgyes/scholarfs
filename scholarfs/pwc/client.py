"""The read-only Papers with Code client over MCP (D13)."""

import contextlib
import json
import threading
from collections.abc import Mapping
from errno import EIO, ENOENT, ENOTSUP
from typing import Any

from scholarfs.net.api import Api
from scholarfs.net.shelf import Shelf
from scholarfs.pwc.failure import PwcError
from scholarfs.pwc.protocol import SCHEMA, VERSION
from scholarfs.pwc.rpc import rpc

PAGES = 20
TTL = 3600.0


class Client:
    """Calls the advertised tools of the PwC MCP server.

    ``server/discover`` and ``tools/list`` run once and stay valid for the
    ``ttlMs`` of the server; a tool that the list lacks is ``unsupported``.
    With a shelf, a tool result is kept there and answers the same call
    again without discovery; an error is never kept.

    :ivar api: The PwC requests and their budget.
    :ivar lock: Serializes discovery.
    :ivar catalog: The advertised tools by name; ``None`` before discovery.
    :ivar expires: The monotonic time at which discovery runs again.
    :ivar shelf: The kept tool results, or ``None`` to keep none.
    """

    api: Api
    lock: threading.Lock
    catalog: dict[str, dict[str, Any]] | None
    expires: float
    shelf: Shelf | None

    def __init__(self, api: Api, *, shelf: Shelf | None = None) -> None:
        """Create a client that has not discovered the server.

        Args:
            api: The PwC requests and their budget.
            shelf: The kept tool results, or ``None`` to keep none.
        """
        self.api = api
        self.lock = threading.Lock()
        self.catalog = None
        self.expires = 0.0
        self.shelf = shelf

    def tools(self, *, urgent: bool = True) -> Mapping[str, dict[str, Any]]:
        """Return the advertised tools, discovered again when stale.

        Args:
            urgent: Whether a filesystem callback waits.

        Returns:
            The tool descriptions by name.

        Raises:
            PwcError: ``ENOTSUP`` at stage ``negotiate`` for a server
                without protocol ``2026-07-28``.
        """
        with self.lock:
            if self.catalog is not None and self.api.gate.clock() < self.expires:
                return self.catalog
            found = rpc(self.api, "server/discover", {}, urgent=urgent)
            if VERSION not in found.get("supportedVersions", []):
                detail = {"stage": "negotiate", "method": "server/discover"}
                raise PwcError(ENOTSUP, f"the server lacks MCP {VERSION}", detail)
            catalog: dict[str, dict[str, Any]] = {}
            params: dict[str, Any] = {}
            for _ in range(PAGES):
                listed = rpc(self.api, "tools/list", params, urgent=urgent)
                catalog |= {t["name"]: t for t in listed.get("tools", [])}
                if not (cursor := listed.get("nextCursor")):
                    break
                params = {"cursor": cursor}
            ttl = found.get("ttlMs")
            seconds = ttl / 1000 if isinstance(ttl, int | float) and ttl > 0 else TTL
            self.catalog, self.expires = catalog, self.api.gate.clock() + seconds
            return catalog

    def supports(self, tool: str, *, urgent: bool = True) -> bool:
        """Return whether the server advertises ``tool``."""
        return tool in self.tools(urgent=urgent)

    def call(
        self, tool: str, arguments: dict[str, Any], *, urgent: bool = True
    ) -> dict[str, Any]:
        """Call ``tool`` and return its structured result.

        Args:
            tool: The advertised tool name.
            arguments: Its arguments.
            urgent: Whether a filesystem callback waits.

        Returns:
            ``structuredContent``, or the equal JSON of the text result.

        Raises:
            PwcError: ``ENOTSUP`` for a tool that the server lacks or a
                result that asks for input; ``EIO`` for a tool error or a
                result of another schema; ``ENOENT`` for a record that the
                catalog does not hold.
        """
        parts = ["pwc", tool, arguments]
        if self.shelf is not None and (kept := self.shelf.get(parts)) is not None:
            return kept
        detail: dict[str, object] = {"stage": "call", "method": "tools/call"}
        detail |= {"tool": tool, "page": arguments.get("page")}
        if not self.supports(tool, urgent=urgent):
            raise PwcError(
                ENOTSUP, f"{tool}: unsupported", detail | {"stage": "discovery"}
            )
        params = {"name": tool, "arguments": arguments}
        result = rpc(self.api, "tools/call", params, urgent=urgent)
        if result.get("resultType", "complete") != "complete":
            raise PwcError(
                ENOTSUP, f"{tool}: {result['resultType']}: unsupported", detail
            )
        texts = [
            c.get("text", "")
            for c in result.get("content", [])
            if c.get("type") == "text"
        ]
        if result.get("isError"):
            text = " ".join(texts)
            code = ENOENT if "not_found:" in text else EIO
            raise PwcError(code, f"{tool}: {text[:500]}", detail)
        data = result.get("structuredContent")
        if data is None and texts:
            with contextlib.suppress(ValueError):
                data = json.loads(texts[0])
        if not isinstance(data, dict) or data.get("schema_version", SCHEMA) != SCHEMA:
            raise PwcError(EIO, f"{tool}: no result of schema {SCHEMA}", detail)
        if self.shelf is not None:
            self.shelf.put(parts, data)
        return data
