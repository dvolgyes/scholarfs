"""The Hub paper record of an arXiv ID, with its verdict."""

from errno import EIO
from typing import Any

from scholarfs.errors import FsError
from scholarfs.hf.encoded import encoded
from scholarfs.net.api import Api


def paper(api: Api, base: str) -> dict[str, Any]:
    """Return the verdict on the Hub paper of ``base``; one request.

    The record matches only when the Hub returns the same ID. A 404 is
    an answer, not a failure: the Hub has no page for the paper.

    Args:
        api: The Hub client.
        base: An arXiv ID without a version.

    Returns:
        ``state`` (``matched``, ``missing`` or ``conflict``), ``arxiv``,
        ``reason`` and, on a match, ``paper``.

    Raises:
        FsError: ``EIO`` for an answer that is neither a record nor a 404.
    """
    reply = api.call("GET", f"/api/papers/{encoded(base)}")
    found: dict[str, Any] = {"arxiv": base}
    match reply.status, reply.data:
        case 404, _:
            return found | {"state": "missing", "reason": "the Hub has no page for it"}
        case 200, {"id": str() as key} as record if key == base:
            return found | {"state": "matched", "reason": None, "paper": record}
        case 200, {"id": str() as key}:
            return found | {"state": "conflict", "reason": f"the Hub returned {key!r}"}
    raise FsError(EIO, f"GET /api/papers/{base}: HTTP {reply.status} without a record")
