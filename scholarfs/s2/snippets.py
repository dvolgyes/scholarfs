"""``GET /graph/v1/snippet/search``: ranked passages."""

from typing import Any

from scholarfs.net.api import Api


def snippets(api: Api, text: str, limit: int | None) -> list[dict[str, Any]]:
    """Return the passages for ``text``; the endpoint has no paging.

    Args:
        api: The S2 client.
        text: The query.
        limit: The most passages, or ``None`` for the endpoint default.

    Returns:
        The hits, each with ``snippet``, ``score`` and ``paper``.
    """
    params: dict[str, str | int] = {"query": text}
    if limit is not None:
        params["limit"] = limit
    return api.call("GET", "/graph/v1/snippet/search", params=params).items()
