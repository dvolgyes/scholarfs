"""The single-entry bibliography of a paper record."""

from collections.abc import Mapping
from typing import Any

from scholarfs.bib.escape import escape
from scholarfs.bib.fields import fields


def render(record: Mapping[str, Any]) -> str:
    """Return a BibTeX entry whose citation key is the S2 paper ID.

    The entry also carries ``s2paperid``, so that copying it into a
    collection classifies the paper without a lookup. A journal makes it
    an ``@article``; anything else is ``@misc``.

    Args:
        record: An S2 paper record with ``paperId``.

    Returns:
        The entry, ending with a newline.
    """
    values = {k: v for k, v in fields(record).items() if v not in {None, ""}}
    kind = "article" if "journal" in values else "misc"
    body = "".join(f"  {name} = {{{escape(str(v))}}},\n" for name, v in values.items())
    return f"@{kind}{{{record['paperId']},\n{body}}}\n"
