"""The identity fields of one dropped entry."""

import re
from collections.abc import Mapping

from scholarfs.names.entry import S2_ID
from scholarfs.refs.arxiv import arxiv
from scholarfs.refs.parse import parse

DOI_PREFIX = re.compile(r"(?i)^(?:https?://(?:dx\.)?doi\.org/|doi:)")


def identities(fields: Mapping[str, str]) -> dict[str, str | None]:
    """Return the reference that each identity field gives.

    The fields are ``s2paperid``, ``doi``, and ``eprint`` unless an
    ``archiveprefix`` other than arXiv is set. Braces in values are
    ignored.

    Args:
        fields: The entry fields, with lower-case names.

    Returns:
        Field name to S2 ID, ``DOI:`` or ``ARXIV:`` reference; ``None``
        when the value is malformed. Absent fields have no key.
    """
    value = {k: v.replace("{", "").replace("}", "").strip() for k, v in fields.items()}
    found: dict[str, str | None] = {}
    if "s2paperid" in value:
        own = value["s2paperid"].lower()
        found["s2paperid"] = own if S2_ID.fullmatch(own) else None
    if "doi" in value:
        found["doi"] = parse("DOI:" + DOI_PREFIX.sub("", value["doi"]))
    if "eprint" in value and value.get("archiveprefix", "arXiv").lower() == "arxiv":
        eprint = arxiv(value["eprint"])
        found["eprint"] = eprint and f"ARXIV:{eprint}"
    return found
