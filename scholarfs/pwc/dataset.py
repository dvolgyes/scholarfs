"""One dataset under one task."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Dataset:
    """A dataset of a task's ``list_benchmarks`` listing.

    :ivar task: The task catalog ID.
    :ivar slug: The task slug.
    :ivar info: The listing row of the dataset.
    :ivar where: Its directory under the mountpoint, without the mountpoint.
    """

    task: str
    slug: str
    info: dict[str, Any]
    where: str

    @property
    def key(self) -> str:
        """The dataset catalog ID."""
        return str(self.info["id"])

    @property
    def scope(self) -> dict[str, Any]:
        """The task and dataset of its boards."""
        return {
            "task": {"id": self.task, "slug": self.slug},
            "dataset": {k: self.info.get(k) for k in ("id", "slug", "name", "split")},
        }
