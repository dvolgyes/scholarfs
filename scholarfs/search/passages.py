"""Snippet hits with their source papers resolved."""

from typing import Any

from scholarfs.net.api import Api
from scholarfs.s2.papers import papers
from scholarfs.s2.snippets import snippets
from scholarfs.search.passage import passage


def passages(api: Api, text: str, limit: int | None) -> list[dict[str, Any]]:
    """Return ranked passages, each joined with its paper when S2 knows it.

    The endpoint names a paper by corpus ID; one batch lookup resolves all
    of them. Distinct hits from one paper stay distinct.

    Args:
        api: The S2 client.
        text: The query.
        limit: The most passages, or ``None`` for the endpoint default.

    Returns:
        One record per passage, as ``passage`` builds it.
    """
    hits = snippets(api, text, limit)
    corpus = [(h.get("paper") or {}).get("corpusId") for h in hits]
    known = sorted({c for c in corpus if c is not None}, key=str)
    found = papers(api, [f"CorpusId:{c}" for c in known]) if known else []
    records = dict(zip(known, found, strict=True))
    return [passage(h, records.get(c)) for h, c in zip(hits, corpus, strict=True)]
