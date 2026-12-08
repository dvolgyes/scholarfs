"""The last recommendation result of one collection (D9)."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any

FRESH = "fresh"
STALE = "stale"


@dataclass(frozen=True)
class Result:
    """What ``data/cache/recommendations/<name>.json`` holds.

    :ivar input_revision: The sample revision it answers; ``None`` when unknown.
    :ivar generated_at: When S2 answered; ``None`` before any answer.
    :ivar status: ``fresh``, or ``stale`` after a failed refresh.
    :ivar ids: The recommended papers in provider order, without those
        labelled when it was generated.
    :ivar dropped: The input IDs that S2 did not know.
    """

    input_revision: int | None = None
    generated_at: str | None = None
    status: str = STALE
    ids: tuple[str, ...] = ()
    dropped: tuple[str, ...] = ()

    @classmethod
    def parse(cls, raw: Mapping[str, Any]) -> "Result":
        """Return the result that the stored object ``raw`` holds."""
        revision, at = raw["input_revision"], raw["generated_at"]
        return cls(
            None if revision is None else int(revision),
            None if at is None else str(at),
            str(raw["status"]),
            tuple(map(str, raw["ids"])),
            tuple(map(str, raw["dropped"])),
        )

    def row(self) -> dict[str, Any]:
        """Return the stored object."""
        return {
            "input_revision": self.input_revision,
            "generated_at": self.generated_at,
            "status": self.status,
            "ids": list(self.ids),
            "dropped": list(self.dropped),
        }

    def due(self, revision: int, now: datetime, ttl: float) -> bool:
        """Return whether a refresh should replace this result.

        Args:
            revision: The current sample revision of the collection.
            now: The current time.
            ttl: The age, in seconds, after which a result is refreshed.

        Returns:
            ``True`` for a failed, outdated or old result.
        """
        if self.status != FRESH or self.input_revision != revision:
            return True
        if self.generated_at is None:
            return True
        return (now - datetime.fromisoformat(self.generated_at)).total_seconds() > ttl
