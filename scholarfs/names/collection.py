"""The rules for a collection name (D4)."""

from scholarfs.names.clean import clean
from scholarfs.names.entry import NAME_BYTES

SUFFIXES = (
    "-recommendation",
    "-negative-sample",
    "-hidden",
    ".bibtex",
    "-recommendation.json",
)
LONGEST = max(len(s) for s in SUFFIXES)


def problem(name: str) -> str | None:
    """Return why ``name`` cannot name a collection.

    Args:
        name: The proposed name.

    Returns:
        The reason, or ``None`` when the name is valid.
    """
    reasons = (
        (not name.strip(), "empty name"),
        ("/" in name or "\0" in name, "contains a separator"),
        (name[:1] in {".", "@"}, "begins with '.' or '@'"),
        (name.endswith(SUFFIXES), "ends with a reserved suffix"),
        (name != clean(name), "contains control characters or extra spaces"),
        (len(name.encode()) + LONGEST > NAME_BYTES, "too long for its sibling names"),
    )
    return next((text for bad, text in reasons if bad), None)
