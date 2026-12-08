"""The S2 API form of a reference name."""

import re
from types import MappingProxyType

from scholarfs.names.entry import S2_ID
from scholarfs.names.unescape import unescape

FORMS = MappingProxyType(
    {
        "ARXIV": (
            "ARXIV",
            re.compile(
                r"(\d{4}\.\d{4,5}|[a-z-]+(\.[A-Z]{2})?/\d{7})(v\d+)?", re.IGNORECASE
            ),
        ),
        "DOI": ("DOI", re.compile(r"10\.\d{4,9}/\S+")),
        "CORPUSID": ("CorpusId", re.compile(r"\d{1,12}")),
        "PMID": ("PMID", re.compile(r"\d{1,12}")),
        "ACL": ("ACL", re.compile(r"[A-Za-z0-9.-]{1,64}")),
    }
)


def parse(name: str) -> str | None:
    """Return the ID to send to the Graph API for a reference name.

    The name is a canonical S2 paper ID, or a prefix ``ARXIV:``, ``DOI:``,
    ``CorpusId:``, ``PMID:`` or ``ACL:`` (any case) and an identifier.
    ``%2F`` stands for ``/`` and ``%25`` for ``%``. An arXiv version is dropped.

    Args:
        name: A path component, or the text of a link target.

    Returns:
        The API form, such as ``DOI:10.1/x``, or ``None`` when malformed.
    """
    if S2_ID.fullmatch(name):
        return name
    prefix, sep, rest = name.partition(":")
    form = FORMS.get(prefix.upper())
    if not sep or form is None:
        return None
    spelling, pattern = form
    value = unescape(rest)
    if not pattern.fullmatch(value):
        return None
    if spelling == "ARXIV":
        value = re.sub(r"v\d+$", "", value)
    return f"{spelling}:{value}"
