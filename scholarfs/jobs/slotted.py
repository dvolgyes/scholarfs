"""One job of ``data/jobs.json``, checked."""

from datetime import datetime
from scholarfs.jobs.kinds import KINDS
from scholarfs.jobs.slot import Slot
from scholarfs.names.entry import S2_ID


def slotted(row: dict[str, object]) -> tuple[str, Slot]:
    """Return the name and slot of a saved job; its attempts start again.

    Args:
        row: One item of the ``jobs`` list.

    Returns:
        The job name and its slot.

    Raises:
        ValueError: For an unknown kind, an invalid paper ID or an invalid
            next attempt; ``KeyError`` for a missing field.
        TypeError: For a field of the wrong type.
    """
    kind, key, due, reason = (
        row["job"],
        row["paper_id"],
        row["next_attempt"],
        row["reason"],
    )
    if not (isinstance(kind, str) and isinstance(key, str)):
        raise TypeError(f"a job without a kind or a paper ID: {row!r}")
    if not (isinstance(due, str | None) and isinstance(reason, str | None)):
        raise TypeError(f"a job with a field that is not text: {row!r}")
    if kind not in KINDS or not S2_ID.fullmatch(key):
        raise ValueError(f"not a job: {row!r}")
    if due is not None and datetime.fromisoformat(due).tzinfo is None:
        raise ValueError(f"next attempt without a time zone: {due!r}")
    return f"{kind}:{key}", Slot(0, due, reason)
