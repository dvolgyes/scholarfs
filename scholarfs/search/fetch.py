"""Run a search and keep a stub of each paper hit."""

from typing import Any

from scholarfs.net.api import Api
from scholarfs.search.query import Query
from scholarfs.search.run import run
from scholarfs.store.keep import keep
from scholarfs.store.layout import Layout

PAPERS = frozenset({"search", "search-title"})


def fetch(api: Api, layout: Layout, query: Query) -> list[dict[str, Any]]:
    """Return the hits of ``query``; paper hits become stubs, so ``papers/<id>`` resolves."""
    found = run(api, query)
    if query.root in PAPERS:
        keep(layout, found)
    return found
