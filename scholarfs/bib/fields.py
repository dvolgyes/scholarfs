"""The BibTeX fields of a paper record."""

from collections.abc import Mapping
from typing import Any

from scholarfs.refs.arxiv import arxiv

PAGE = "https://www.semanticscholar.org/paper/"


def fields(record: Mapping[str, Any]) -> dict[str, object]:
    """Return the fields of the entry of ``record``, in output order.

    A journal name makes ``journal``; otherwise the venue becomes
    ``howpublished``. Empty values are dropped by the caller.

    Args:
        record: An S2 paper record with ``paperId``.

    Returns:
        Field name to value.
    """
    key = record["paperId"]
    ids = record.get("externalIds") or {}
    journal = (record.get("journal") or {}).get("name")
    eprint = arxiv(ids.get("ArXiv"))
    authors = (a.get("name") for a in record.get("authors") or [])
    return {
        "title": record.get("title"),
        "author": " and ".join(name for name in authors if name),
        "journal": journal,
        "howpublished": None if journal else record.get("venue"),
        "year": record.get("year"),
        "doi": ids.get("DOI"),
        "eprint": eprint,
        "archiveprefix": "arXiv" if eprint else None,
        "url": PAGE + key,
        "s2paperid": key,
    }
