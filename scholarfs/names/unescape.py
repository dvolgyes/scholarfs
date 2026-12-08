"""The two escapes that a path component can carry."""

import re
from types import MappingProxyType

ESCAPES = MappingProxyType({"%2F": "/", "%2f": "/", "%25": "%"})
PATTERN = re.compile("|".join(ESCAPES))


def unescape(text: str) -> str:
    """Decode ``%2F`` to ``/`` and ``%25`` to ``%`` in one pass; keep all else."""
    return PATTERN.sub(lambda m: ESCAPES[m[0]], text)
