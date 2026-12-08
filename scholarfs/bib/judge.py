"""Whether one claim names exactly one paper."""

from collections.abc import Mapping

from scholarfs.bib.claim import Claim


def judge(claim: Claim, found: Mapping[str, str | None]) -> str | None:
    """Return why ``claim`` names no single paper; ``None`` when it names one.

    Args:
        claim: The claim of one entry.
        found: Each reference to its canonical S2 ID, or ``None`` when S2
            does not know it.

    Returns:
        The problem, or ``None``.
    """
    if claim.problem:
        return claim.problem
    if missing := sorted(r for r in claim.refs if found[r] is None):
        return f"unknown to S2: {', '.join(missing)}"
    if len({found[r] for r in claim.refs}) > 1:
        return "identifiers name different papers"
    return None
