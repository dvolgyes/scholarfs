"""The upstream request of one search."""

from typing import Any

from scholarfs.net.api import Api
from scholarfs.s2.collect import collect
from scholarfs.s2.fields import AUTHOR_HIT, LISTED
from scholarfs.s2.match import match
from scholarfs.search.passages import passages
from scholarfs.search.query import Query


def run(api: Api, query: Query) -> list[dict[str, Any]]:
    """Return the hits of ``query`` in provider order."""
    match query.root:
        case "search":
            params: dict[str, str | int] = {"query": query.text, "fields": LISTED}
            return collect(api, query.endpoint, params, query.limit, size=100)
        case "search-author":
            params = {"query": query.text, "fields": AUTHOR_HIT}
            return collect(api, query.endpoint, params, query.limit, size=1000)
        case "search-title":
            return match(api, query.text)[: query.limit]
        case _:
            return passages(api, query.text, query.limit)
