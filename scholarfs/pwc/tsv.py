"""A tab-separated table."""

from collections.abc import Iterable, Sequence
from typing import Any


def tsv(header: Sequence[str], rows: Iterable[dict[str, Any]]) -> bytes:
    """Return ``header`` and one line per row; tabs and newlines in cells become spaces."""
    lines = ["\t".join(header)]
    for row in rows:
        cells = (
            " ".join(str(row.get(k) if row.get(k) is not None else "").split())
            for k in header
        )
        lines.append("\t".join(cells))
    return ("\n".join(lines) + "\n").encode()
