"""The ``list_papers`` arguments of a feed."""

from datetime import date
from typing import Any

from scholarfs.pwc.bounds import bounds
from scholarfs.pwc.feeds import FEEDS, KINDS


def arguments(kind: str, slug: str | None, name: str, today: date) -> dict[str, Any]:
    """Return the order, dates and entity filter of feed ``name``.

    Args:
        kind: ``tasks`` or ``methods``.
        slug: The named entity; ``None`` for the root feed of ``kind``.
        name: The feed name.
        today: The UTC date of the listing.

    Returns:
        The filters, without page and limit.
    """
    order, days = FEEDS[name]
    scope = {} if slug is None else {KINDS[kind]: slug}
    return {"order_by": order, "order_direction": "desc"} | bounds(days, today) | scope
