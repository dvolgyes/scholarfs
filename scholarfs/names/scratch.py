"""Editor scratch files, staged apart from the library (D21)."""

import fnmatch

SCRATCH = (".*.sw?", "*~", ".#*", "#*#", "4913", ".goutputstream-*", "*.tmp")


def scratch(name: str, *, patterns: tuple[str, ...] = SCRATCH) -> bool:
    """Return whether ``name`` matches a scratch pattern.

    Args:
        name: The file name.
        patterns: Shell patterns, matched with case.

    Returns:
        ``True`` for a scratch file.
    """
    return any(fnmatch.fnmatchcase(name, p) for p in patterns)
