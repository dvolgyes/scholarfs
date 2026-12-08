"""A Graph API read of one thing that may not exist."""

from urllib.parse import quote

from scholarfs.net.api import Api
from scholarfs.net.reply import Reply


def lookup(
    api: Api,
    parts: tuple[str, ...],
    params: dict[str, str | int],
    *,
    urgent: bool = True,
) -> Reply | None:
    """Return the 200 reply of ``GET /graph/v1/<parts>``; ``None`` for 400 or 404.

    Each part is percent-encoded whole, so an ID cannot add a path segment.

    Args:
        api: The S2 client.
        parts: The path segments below ``/graph/v1``.
        params: The query parameters.
        urgent: Whether a filesystem callback waits.

    Returns:
        The reply, or ``None`` when the provider has no such thing.
    """
    path = "/graph/v1/" + "/".join(quote(p, safe="") for p in parts)
    reply = api.call("GET", path, params=params, urgent=urgent)
    return None if reply.status in {400, 404} else reply
