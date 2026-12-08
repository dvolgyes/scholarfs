"""All pages of a paged PwC tool."""

from typing import Any

from scholarfs.pwc.client import Client

LIMIT = 25
CAP = 100


def pages(
    client: Client, tool: str, arguments: dict[str, Any], field: str, *, cap: int = CAP
) -> dict[str, Any]:
    """Follow ``next_page`` from page 1 with the same filters.

    Coverage is ``complete`` when a page reports no next page; a cap or a
    repeated page makes it ``partial``.

    Args:
        client: The MCP client.
        tool: The paged tool.
        arguments: Its filters.
        field: The key of the rows in each page.
        cap: The most pages to read.

    Returns:
        ``rows``, ``coverage``, ``pages`` read and the ``reported`` count.
    """
    rows: list[Any] = []
    seen: set[int] = set()
    page, coverage, reported = 1, "partial", None
    while page not in seen and len(seen) < cap:
        seen.add(page)
        found = client.call(tool, arguments | {"page": page, "limit": LIMIT})
        rows.extend(found.get(field) or [])
        reported = found.get("evaluation_count", reported)
        following = found.get("next_page")
        if not isinstance(following, int):
            coverage = "complete"
            break
        page = following
    return {
        "rows": rows,
        "coverage": coverage,
        "pages": len(seen),
        "reported": reported,
    }
