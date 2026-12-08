"""The state of a schema 2 ``library.json`` object."""

from typing import Any

from scholarfs.state.collection import Collection
from scholarfs.state.label import Label
from scholarfs.state.library import Library

TOP = frozenset(
    {"schema_version", "revision", "last_event_id", "collections", "aliases"}
)
BODY = frozenset({"sample_revision", "papers"})


def decode(raw: dict[str, Any]) -> Library:
    """Return the state of ``raw``; unknown keys are kept for the next write.

    Args:
        raw: The parsed ``library.json``.

    Returns:
        The state.
    """
    collections = {
        name: Collection(
            int(body.get("sample_revision", 0)),
            {p: Label(v) for p, v in body.get("papers", {}).items()},
            {k: v for k, v in body.items() if k not in BODY},
        )
        for name, body in raw.get("collections", {}).items()
    }
    return Library(
        int(raw.get("revision", 0)),
        int(raw.get("last_event_id", 0)),
        collections,
        dict(raw.get("aliases", {})),
        {k: v for k, v in raw.items() if k not in TOP},
    )
