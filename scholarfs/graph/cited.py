"""The bibliography of the saved outgoing references of a paper."""

from scholarfs.bib.bibliography import bibliography
from scholarfs.graph.coverage import coverage
from scholarfs.graph.linked import linked
from scholarfs.graph.sheets import sheets
from scholarfs.graph.views import REFERENCES, SIDES
from scholarfs.store.known import known
from scholarfs.store.layout import Layout


def cited(layout: Layout, key: str) -> bytes | None:
    """Return ``<id>-references.bib``; ``None`` before a page is saved.

    The file holds one entry per resolved paper ID of the saved pages. A
    leading ``@comment``, which BibTeX skips, says whether the pages are
    complete or partial and which are saved. An empty list is complete
    only when S2 confirmed it.

    Args:
        layout: The library paths.
        key: The canonical paper ID.

    Returns:
        The bytes, or ``None``.
    """
    saved = sheets(layout, key, REFERENCES)
    if not saved:
        return None
    state = coverage(saved)
    pages = ", ".join(map(str, saved))
    head = (
        f"@comment{{scholarfs: the references of {key}; {state['state']}; "
        f"saved pages {pages} of size {saved[min(saved)].size}; "
        f"fetched {state['fetched_at']}}}\n"
    )
    ids = [r["paperId"] for s in saved.values() for r in linked(s, SIDES[REFERENCES])]
    body = bibliography(ids, lambda k: known(layout, k))
    return (head + ("\n" if body else "") + body).encode()
