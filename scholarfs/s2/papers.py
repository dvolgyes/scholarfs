"""``POST /graph/v1/paper/batch``: papers by known IDs."""

from collections.abc import Sequence
from errno import EIO
from itertools import batched
from typing import Any

from scholarfs.errors import FsError
from scholarfs.net.api import Api
from scholarfs.s2.fields import DETAIL

BATCH = 500


def papers(
    api: Api, ids: Sequence[str], *, urgent: bool = True
) -> list[dict[str, Any] | None]:
    """Return the record of each ID, in order; ``None`` for an unknown one.

    Args:
        api: The S2 client.
        ids: IDs in any form that ``refs.parse`` returns.
        urgent: Whether a filesystem callback waits.

    Returns:
        One record or ``None`` per ID.

    Raises:
        FsError: ``EIO`` when a reply does not hold one row per ID.
    """
    found: list[dict[str, Any] | None] = []
    for chunk in batched(ids, BATCH):
        reply = api.call(
            "POST",
            "/graph/v1/paper/batch",
            params={"fields": DETAIL},
            body={"ids": list(chunk)},
            urgent=urgent,
        )
        if reply.status == 400:
            found += [None] * len(chunk)
            continue
        if not isinstance(reply.data, list) or len(reply.data) != len(chunk):
            raise FsError(EIO, "paper batch: one row per ID expected")
        found += [row if isinstance(row, dict) else None for row in reply.data]
    return found
