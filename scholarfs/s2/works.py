"""``GET /graph/v1/author/{id}/papers``: the papers of one author."""

from scholarfs.net.api import Api
from scholarfs.s2.fields import LISTED
from scholarfs.s2.lookup import lookup
from scholarfs.s2.page import Page

SIZE = 1000


def works(api: Api, author: str, *, offset: int = 0, limit: int = SIZE) -> Page | None:
    """Return one page of an author's papers; ``None`` for an unknown author."""
    params: dict[str, str | int] = {"fields": LISTED, "offset": offset, "limit": limit}
    reply = lookup(api, ("author", author, "papers"), params)
    return None if reply is None else Page.read(reply)
