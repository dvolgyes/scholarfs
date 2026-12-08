"""The hits of an offset-paged search, up to a limit."""

from typing import Any

from scholarfs.net.api import Api
from scholarfs.s2.page import Page


def collect(
    api: Api, path: str, params: dict[str, str | int], limit: int | None, *, size: int
) -> list[dict[str, Any]]:
    """Return at most ``limit`` hits of a search, in provider order.

    Without a limit, one request without paging parameters returns the
    endpoint's default count. With one, each page asks for what remains.

    Args:
        api: The S2 client.
        path: The search endpoint.
        params: The query and fields.
        limit: The most hits, or ``None`` for the endpoint default.
        size: The most hits that one request returns.

    Returns:
        The hits.
    """
    if limit is None:
        return api.call("GET", path, params=params).items()
    hits: list[dict[str, Any]] = []
    offset = 0
    while len(hits) < limit:
        want = min(size, limit - len(hits))
        page = Page.read(
            api.call("GET", path, params=params | {"offset": offset, "limit": want})
        )
        hits += page.items
        if page.next is None or not page.items:
            break
        offset = page.next
    return hits[:limit]
