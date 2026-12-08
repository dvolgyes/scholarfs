"""What the batch lookup says each reference names."""

from collections.abc import Callable, Sequence
from typing import Any


def answers(
    refs: Sequence[str],
    rows: Sequence[dict[str, Any] | None],
    canonical: Callable[[str], str],
) -> dict[str, str | None]:
    """Return each reference to its canonical S2 ID; ``None`` when S2 has no paper.

    Args:
        refs: The references that the lookup asked for, in request order.
        rows: The lookup answer, one row per reference.
        canonical: Maps an S2 ID to its canonical ID.

    Returns:
        Reference to canonical ID or ``None``.
    """
    return {
        ref: canonical(row["paperId"]) if row and row.get("paperId") else None
        for ref, row in zip(refs, rows, strict=True)
    }
