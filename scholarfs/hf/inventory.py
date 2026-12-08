"""The Hub resources that cite a paper, across their listing pages."""

from errno import EIO
from typing import Any

from scholarfs.errors import FsError
from scholarfs.hf.hubitem import hubitem
from scholarfs.hf.nextpath import nextpath
from scholarfs.net.api import Api

LIMIT = 1000
CAP = 10


def inventory(api: Api, base: str, kind: str, *, cap: int = CAP) -> dict[str, Any]:
    """Return the ``kind`` resources tagged ``arxiv:<base>``, following the next links.

    A failed page fails the whole inventory, so a saved one is never
    replaced by a part of it.

    Args:
        api: The Hub client.
        base: An arXiv ID without a version.
        kind: ``models``, ``datasets`` or ``spaces``.
        cap: The most pages.

    Returns:
        ``items``, ``pages``, ``coverage`` and ``reasons``.

    Raises:
        FsError: ``EIO`` when a page is not a list; the failure of a request.
    """
    path: str | None = f"/api/{kind}"
    params: dict[str, str | int] | None = {"filter": f"arxiv:{base}", "limit": LIMIT}
    items: list[dict[str, Any]] = []
    pages = 0
    while path is not None and pages < cap:
        reply = api.call("GET", path, params=params)
        if reply.status != 200 or not isinstance(reply.data, list):
            raise FsError(EIO, f"GET /api/{kind}: HTTP {reply.status} without a list")
        pages += 1
        items += filter(None, (hubitem(kind, r, "hub_filter") for r in reply.data))
        path, params = nextpath(reply.more, kind), None
        if reply.more is not None and path is None:
            raise FsError(EIO, f"GET /api/{kind}: a next link outside the listing")
    reasons = [] if path is None else [{"reason": "cap", "pages": pages}]
    coverage = "partial" if reasons else "complete"
    return {"items": items, "pages": pages, "coverage": coverage, "reasons": reasons}
