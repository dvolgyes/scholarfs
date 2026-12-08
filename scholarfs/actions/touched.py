"""The mount paths whose kernel cache a commit makes stale."""

from scholarfs.actions.changed import changed
from scholarfs.names.collection import SUFFIXES
from scholarfs.state.event import Event


def touched(events: list[Event]) -> list[str]:
    """Return ``collections/`` and every view and sibling file of each changed collection."""
    return ["/collections"] + [
        f"/collections/{name}{suffix}"
        for name in changed(events)
        for suffix in ("", *SUFFIXES)
    ]
