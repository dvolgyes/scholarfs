"""A provider answer kept with its fetch time."""

from dataclasses import dataclass
from typing import Any

from scholarfs.errors import FsError


@dataclass(frozen=True)
class Snapshot:
    """The last complete answer to one provider operation.

    :ivar data: The answer.
    :ivar fetched: When it arrived, as an ISO 8601 UTC stamp.
    :ivar stale: The failure of the last refresh; ``None`` when current.
    """

    data: dict[str, Any]
    fetched: str
    stale: FsError | None = None
