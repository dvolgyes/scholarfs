"""The ``ranking.json`` of a feed page."""

from typing import Any

from scholarfs.pwc.snapshot import Snapshot

TREND = "the provider's trend order needs a trend score from the last 24 hours"


def ranking(
    view: dict[str, Any], page: Snapshot, ids: list[str], unresolved: list[str]
) -> dict[str, Any]:
    """Return the scope, order, dates, fetch times, ordered IDs and coverage.

    Unresolved memberships or a capped listing make coverage partial; a
    kept old page is ``stale``.

    Args:
        view: The ``path``, ``scope``, ``sort``, ``dates`` and ``page`` of the view.
        page: The feed page snapshot.
        ids: The ranked catalog IDs, in rank order.
        unresolved: The IDs whose tags are not known yet.

    Returns:
        The JSON object.
    """
    data = page.data
    partial = unresolved or data["coverage"] != "complete"
    found: dict[str, Any] = view | {
        "source": "mcp:list_papers",
        "built": page.fetched,
        "fetched": {"first": data["first"], "last": data["last"]},
        "provider_pages": data["pages"],
        "provider_count": data["count"],
        "applied_filters": data["filters"],
        "provider_scope": data["scope"],
        "capped": data["capped"],
        "ids": ids,
        "unresolved": unresolved,
        "coverage": "partial" if partial else "complete",
    }
    if (
        view["scope"]["entity"] is None
        and view["sort"] == "trending"
        and not view["dates"]
    ):
        found["note"] = TREND
    if page.stale:
        found["stale"] = {"errno": page.stale.code, "reason": page.stale.message}
    return found
