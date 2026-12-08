"""The ranks of the rows of a feed page."""

from typing import Any

from scholarfs.pwc.patterns import PWC_ID


def ranked(rows: list[dict[str, Any]], start: int) -> list[tuple[int, dict[str, Any]]]:
    """Return the first occurrence of each catalog ID, numbered from ``start``.

    The upstream order holds; a row without a well-formed ID is left out.
    """
    seen: set[str] = set()
    kept = []
    for row in rows:
        key = str(row.get("id"))
        if PWC_ID.fullmatch(key) and key not in seen:
            seen.add(key)
            kept.append(row)
    return list(enumerate(kept, start))
