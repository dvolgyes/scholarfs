"""The catalog ID in the name of a ranked entry."""

import re

RANKED = re.compile(r"[0-9]{8} - ([0-9]{1,12})(?: - .*)?", re.DOTALL)


def rankname(name: str) -> str | None:
    """Return the catalog ID of ``<rank> - <id> - <title>``; ``None`` for another form."""
    found = RANKED.fullmatch(name)
    return found[1] if found else None
