"""One filesystem page of a PwC paper feed: four provider pages of 25."""

from collections.abc import Callable
from datetime import datetime
from typing import Any

from scholarfs.pwc.client import Client
from scholarfs.pwc.pages import CAP, LIMIT
from scholarfs.stamp import stamp

SPAN = 4


def sheet(
    client: Client,
    filters: dict[str, Any],
    number: int,
    *,
    clock: Callable[[], datetime],
) -> dict[str, Any]:
    """Return the rows of page ``number``, which holds ranks ``100(n-1)+1`` on.

    Page ``n`` reads provider pages ``4(n-1)+1`` to ``4n`` and stops at the
    first one without ``next_page``. A stop at the provider's 100-page cap
    while it reports more rows is ``capped`` and partial.

    Args:
        client: The MCP client.
        filters: The ``list_papers`` filters.
        number: The filesystem page, from 1.
        clock: The current time, for the first and last fetch times.

    Returns:
        ``rows``, ``more``, ``capped``, ``coverage``, the provider ``pages``,
        ``count``, the ``requested`` filters, the ``filters`` and ``scope``
        as the provider applied them,
        and the ``first`` and ``last`` fetch times.
    """
    rows: list[Any] = []
    first, found, page = stamp(clock()), {}, 0
    for page in range(SPAN * (number - 1) + 1, SPAN * number + 1):
        found = client.call("list_papers", filters | {"page": page, "limit": LIMIT})
        rows.extend(found.get("items") or [])
        if found.get("next_page") != page + 1:
            break
    data = found.get("data") or {}
    count = data.get("count")
    capped = page == CAP and isinstance(count, int) and count > CAP * LIMIT
    return {
        "rows": rows,
        "more": found.get("next_page") == page + 1,
        "capped": capped,
        "coverage": "partial" if capped else "complete",
        "pages": [SPAN * (number - 1) + 1, page],
        "count": count,
        "requested": filters,
        "filters": data.get("applied_filters"),
        "scope": data.get("scope"),
        "first": first,
        "last": stamp(clock()),
    }
