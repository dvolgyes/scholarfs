"""One line of ``history.jsonl`` (D9)."""

from dataclasses import dataclass

from scholarfs.state.change import Change

FIELDS = (("id", int), ("revision", int), ("action", str))


@dataclass(frozen=True)
class Event:
    """A committed change with its position in the log.

    :ivar id: Increases by one per event, in commit order.
    :ivar revision: The revision of the gesture; shared by its events.
    :ivar at: The UTC commit time, ``YYYY-MM-DDTHH:MM:SSZ``.
    :ivar change: What changed.
    """

    id: int
    revision: int
    at: str
    change: Change

    def row(self) -> dict[str, object]:
        """Return the JSON object of the line."""
        return {
            "id": self.id,
            "revision": self.revision,
            "at": self.at,
            "action": self.change.action,
            "collection": self.change.collection,
            "paper_id": self.change.paper,
            "from": self.change.old,
            "to": self.change.new,
        }

    @classmethod
    def parse(cls, row: object) -> "Event":
        """Return the event of a parsed JSON line.

        Args:
            row: The parsed line.

        Returns:
            The event.

        Raises:
            ValueError: When ``row`` lacks an integer ``id`` or ``revision``,
                or a string ``action``.
        """
        if not isinstance(row, dict) or any(
            not isinstance(row.get(k), t) for k, t in FIELDS
        ):
            raise ValueError(f"not an event: {row!r}")
        change = Change(
            row["action"],
            row.get("collection"),
            row.get("paper_id"),
            row.get("from"),
            row.get("to"),
        )
        return cls(row["id"], row["revision"], str(row.get("at", "")), change)
