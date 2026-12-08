"""The background jobs that a set of papers needs."""

from collections.abc import Iterable

from scholarfs.jobs.wanted import wanted
from scholarfs.state.label import Label
from scholarfs.state.library import Library
from scholarfs.store.layout import Layout


def needed(layout: Layout, state: Library, keys: Iterable[str]) -> list[str]:
    """Return the missing jobs of each paper of ``keys`` that is positive somewhere.

    Args:
        layout: The library paths.
        state: The library state.
        keys: Paper IDs, such as those of the committed events.

    Returns:
        The job names, in paper order.
    """
    positive = {
        key
        for found in state.collections.values()
        for key, label in found.papers.items()
        if label is Label.POSITIVE
    }
    return [
        name
        for key in dict.fromkeys(keys)
        if key in positive
        for name in wanted(layout, key)
    ]
