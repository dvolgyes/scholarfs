"""The identity of a feed page in ``ranking.json``."""

from typing import Any


def view(
    kind: str, slug: str | None, name: str, number: int, requested: dict[str, Any]
) -> dict[str, Any]:
    """Return the ``path``, ``scope``, ``sort``, ``dates`` and ``page`` of a feed page.

    Args:
        kind: ``tasks`` or ``methods``.
        slug: The named entity; ``None`` for the root feed.
        name: The feed name.
        number: The filesystem page.
        requested: The ``list_papers`` filters that built the page.

    Returns:
        The JSON object; ``path`` is relative to the mountpoint.
    """
    scope = kind if slug is None else f"{kind}/{slug}"
    return {
        "path": f"/paperswithcode.co/{scope}/{name}",
        "scope": {"kind": kind, "entity": slug},
        "sort": requested["order_by"],
        "dates": {k: v for k, v in requested.items() if k.startswith("published")},
        "page": number,
    }
