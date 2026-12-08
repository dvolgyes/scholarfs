"""The state and evidence of a match check."""

from scholarfs.pwc.matches import Row


def verdict(state: str, *evidence: str) -> Row:
    """Return ``state`` with its ``evidence``."""
    return {"state": state, "evidence": list(evidence)}
