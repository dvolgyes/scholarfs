"""The papers that one page of a relationship list names."""

from typing import Any

from scholarfs.graph.sheet import Sheet
from scholarfs.names.entry import S2_ID


def linked(sheet: Sheet, side: str) -> list[dict[str, Any]]:
    """Return the paper record on ``side`` of each edge that has a valid ID.

    An edge to a paper without an S2 ID stays in the saved page and is
    left out here. The first edge to a paper wins.

    Args:
        sheet: The page.
        side: ``citedPaper`` or ``citingPaper``.

    Returns:
        The records, in provider order.
    """
    found: dict[str, dict[str, Any]] = {}
    for item in sheet.items:
        record = item.get(side)
        if isinstance(record, dict) and S2_ID.fullmatch(str(record.get("paperId"))):
            found.setdefault(record["paperId"], record)
    return list(found.values())
