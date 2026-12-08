"""The generated bibliography of a set of papers."""

from collections.abc import Callable, Iterable, Mapping
from typing import Any

from scholarfs.bib.render import render
from scholarfs.bib.stub import stub

type Find = Callable[[str], Mapping[str, Any] | None]


def bibliography(ids: Iterable[str], find: Find) -> str:
    """Return one entry per paper ID, sorted by ID; empty for no papers.

    Args:
        ids: S2 paper IDs.
        find: Returns the known record of an ID, or ``None`` while pending.

    Returns:
        The entries, separated by blank lines.
    """
    return "\n".join(
        render(record) if (record := find(key)) else stub(key)
        for key in sorted(set(ids))
    )
