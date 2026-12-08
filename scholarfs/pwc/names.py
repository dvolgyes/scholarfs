"""The names of the tag rows of a PwC record."""

from typing import Any


def names(rows: list[dict[str, Any]] | None) -> list[str]:
    """Return the ``name`` of each row; no rows give an empty list."""
    return [row["name"] for row in rows or []]
