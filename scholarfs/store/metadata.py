"""The content of ``<id>-metadata.json``."""

from collections.abc import Mapping
from typing import Any

from scholarfs.bib.fields import PAGE

UNFETCHED = "unfetched"


def metadata(record: Mapping[str, Any]) -> dict[str, Any]:
    """Return the metadata snapshot of an S2 paper record.

    Unknown scalars are ``None``. Relationship status is ``unfetched``
    until the graph pages are saved.

    Args:
        record: An S2 paper record with ``paperId``.

    Returns:
        The snapshot.
    """
    key = record["paperId"]
    ids = record.get("externalIds") or {}
    pdf = (record.get("openAccessPdf") or {}).get("url") or None
    return {
        "paper_id": key,
        "corpus_id": record.get("corpusId"),
        "title": record.get("title"),
        "authors": [
            {"name": a.get("name"), "author_id": a.get("authorId")}
            for a in record.get("authors") or []
        ],
        "year": record.get("year"),
        "venue": record.get("venue") or None,
        "publication_date": record.get("publicationDate"),
        "doi": ids.get("DOI"),
        "external_ids": ids,
        "url": PAGE + key,
        "pdf_url": pdf,
        "citation_count": record.get("citationCount"),
        "reference_count": record.get("referenceCount"),
        "abstract_available": bool(record.get("abstract")),
        "relationships": {"references": UNFETCHED, "citations": UNFETCHED},
    }
