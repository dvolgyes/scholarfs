"""Where the PDF of a paper record comes from (D24)."""

import re
from collections.abc import Mapping
from typing import Any

from scholarfs.pdf.target import target

ARXIV = re.compile(r"\d{4}\.\d{4,5}(v\d+)?|[a-z]+(-[a-z]+)*(\.[A-Z]{2})?/\d{7}(v\d+)?")


def source(record: Mapping[str, Any]) -> tuple[str, str] | None:
    """Return the origin and URL of the PDF of an S2 record; ``None`` without one.

    ``openAccessPdf.url`` comes first when a fetch may request it; an empty
    URL beside a disclaimer is not usable. Then comes the arXiv PDF of the
    record's arXiv identifier, which must have the form of one. PwC
    ``pdf_url`` is not consulted yet.
    """
    access = record.get("openAccessPdf")
    url = access.get("url") if isinstance(access, Mapping) else None
    if isinstance(url, str) and target(url) is not None:
        return "semantic-scholar", url
    ids = record.get("externalIds")
    arxiv = ids.get("ArXiv") if isinstance(ids, Mapping) else None
    if isinstance(arxiv, str) and ARXIV.fullmatch(arxiv):
        return "arxiv", f"https://arxiv.org/pdf/{arxiv}"
    return None
