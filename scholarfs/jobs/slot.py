"""The queue record of one background job."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Slot:
    """The attempts of one job and when the next one runs.

    :ivar attempts: The failed attempts in this mount.
    :ivar due: The next attempt, as ``stamp`` writes it; ``None`` for now,
        or after the last attempt of a failed job.
    :ivar reason: Why the last attempt failed; ``None`` before a failure.
    """

    attempts: int = 0
    due: str | None = None
    reason: str | None = None

    def row(self, name: str) -> dict[str, object]:
        """Return the JSON object of job ``name``, as ``jobs.json`` shows it."""
        kind, _, key = name.partition(":")
        return {
            "job": kind,
            "paper_id": key,
            "attempts": self.attempts,
            "next_attempt": self.due,
            "reason": self.reason,
        }
