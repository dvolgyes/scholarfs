"""The collections that a commit changes."""

from scholarfs.state.change import Action
from scholarfs.state.event import Event


def changed(events: list[Event]) -> list[str]:
    """Return the sorted names of the collections that ``events`` change; a rename gives both."""
    names: set[str] = set()
    for event in events:
        change = event.change
        if change.action == Action.RENAME:
            names.update(n for n in (change.old, change.new) if n)
        elif change.collection:
            names.add(change.collection)
    return sorted(names)
