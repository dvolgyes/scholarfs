"""One state change, before it is committed as an event."""

from dataclasses import dataclass
from enum import StrEnum

Action = StrEnum(
    "Action",
    [
        ("CREATE", "create_collection"),
        ("RENAME", "rename_collection"),
        ("REMOVE", "remove_collection"),
        ("CLASSIFY", "classify"),
        ("ALIAS", "alias"),
    ],
)


@dataclass(frozen=True)
class Change:
    """One state change; ``action`` is an ``Action`` value.

    Schema 1 history may hold other actions; replay refuses them.

    :ivar action: The kind of change.
    :ivar collection: The collection; for a rename, the old name.
    :ivar paper: The paper; for an alias, the retired ID.
    :ivar old: The label or name before; ``None`` when unset.
    :ivar new: The label or name after; for an alias, the canonical ID.
    """

    action: str
    collection: str | None = None
    paper: str | None = None
    old: str | None = None
    new: str | None = None
