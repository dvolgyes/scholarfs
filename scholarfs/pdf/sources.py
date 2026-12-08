"""Every source of the PDF of a paper record, in the order a fetch tries them."""

import re
from collections.abc import Mapping
from typing import Any
from urllib.parse import quote

from scholarfs.openalex.connect import BASE
from scholarfs.pdf.source import source

OPENALEX = "openalex"
DOI = re.compile(r"10\.\d{4,9}/\S{1,300}")


def sources(
    record: Mapping[str, Any], *, openalex: bool
) -> tuple[tuple[str, str], ...]:
    """Return the origin and URL of each PDF source of an S2 record.

    ``source`` gives the first. With ``openalex``, a record whose DOI has
    the form of one adds its OpenAlex work; that URL is the work record,
    and the fetch finds the PDF URL from it.
    """
    found = [] if (first := source(record)) is None else [first]
    ids = record.get("externalIds")
    doi = ids.get("DOI") if isinstance(ids, Mapping) else None
    if openalex and isinstance(doi, str) and DOI.fullmatch(doi):
        found.append((OPENALEX, f"{BASE}/works/doi:{quote(doi, safe='/')}"))
    return tuple(found)
