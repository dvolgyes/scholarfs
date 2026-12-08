"""Why a Hub resource inventory may be incomplete."""

from typing import Any


def gaps(
    listing: dict[str, Any] | None, count: int, total: object
) -> list[dict[str, Any]]:
    """Return the reasons that ``count`` resources may not be all of them.

    Args:
        listing: The ``filter=arxiv:<id>`` inventory; ``None`` when unavailable.
        count: The resources found.
        total: The total that the paper record reports.

    Returns:
        No reason for a finished listing that holds at least the reported total.
    """
    if listing is None:
        return [{"reason": "only the resources embedded in the paper record"}]
    found: list[dict[str, Any]] = list(listing["reasons"])
    if isinstance(total, int) and count < total:
        found.append(
            {"reason": f"the Hub listing ended with {count} of {total} reported"}
        )
    return found
