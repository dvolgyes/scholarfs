"""The ``results.tsv`` columns of one hit."""

from typing import Any

from scholarfs.names.clean import clean


def row(hit: dict[str, Any]) -> tuple[str, str, str, str]:
    """Return the ``id``, ``year``, ``citations`` and ``title`` of a hit.

    A paper hit gives its paper ID and title; an author hit gives its author
    ID and name. Missing values are empty; text never holds a tab or a
    line break.
    """
    key = hit.get("paperId") or hit.get("authorId") or ""
    title = hit.get("title") or hit.get("name") or ""
    year = hit.get("year")
    cites = hit.get("citationCount")
    return (
        clean(str(key)),
        "" if year is None else str(year),
        "" if cites is None else str(cites),
        clean(str(title)),
    )
