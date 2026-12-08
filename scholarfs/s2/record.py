"""The object body of a Graph API lookup."""

from errno import EIO
from typing import Any

from scholarfs.errors import FsError
from scholarfs.net.reply import Reply


def record(reply: Reply | None) -> dict[str, Any] | None:
    """Return the object body of a lookup reply.

    Args:
        reply: The reply of ``lookup``.

    Returns:
        The object, or ``None`` when the lookup found nothing.

    Raises:
        FsError: ``EIO`` when the body is not an object.
    """
    if reply is None:
        return None
    if not isinstance(reply.data, dict):
        raise FsError(EIO, "an object reply was expected")
    return reply.data
