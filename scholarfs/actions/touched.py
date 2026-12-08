"""The mount paths whose kernel cache a commit makes stale."""

from scholarfs.names.collection import SUFFIXES
from scholarfs.state.change import Action
from scholarfs.state.event import Event


def touched(events: list[Event]) -> list[str]:
    """Return ``collections/`` and every view and sibling file of each changed collection."""
    names: set[str] = set()
    for event in events:
        change = event.change
        if change.action == Action.RENAME:
            names.update(n for n in (change.old, change.new) if n)
        elif change.collection:
            names.add(change.collection)
    return ["/collections"] + [
        f"/collections/{name}{suffix}"
        for name in sorted(names)
        for suffix in ("", *SUFFIXES)
    ]
