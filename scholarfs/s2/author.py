"""``GET /graph/v1/author/{id}``: one author record."""

from typing import Any

from scholarfs.net.api import Api
from scholarfs.s2.fields import AUTHOR
from scholarfs.s2.lookup import lookup
from scholarfs.s2.record import record


def author(api: Api, key: str) -> dict[str, Any] | None:
    """Return the author record; ``None`` for an unknown author."""
    return record(lookup(api, ("author", key), {"fields": AUTHOR}))
