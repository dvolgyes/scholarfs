"""The PDF entries of a paper directory: the PDF, its URL, or why it is withheld."""

from collections.abc import Container, Mapping
from typing import Any

from scholarfs.nodes.blob import Blob
from scholarfs.nodes.fetchable import fetchable
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.remote import Remote
from scholarfs.nodes.shortcut import shortcut
from scholarfs.nodes.unavailable import unavailable
from scholarfs.nodes.withheld import withheld
from scholarfs.pdf.source import source
from scholarfs.pdf.sources import sources


def pdfentries(
    mount: Mount, key: str, record: Mapping[str, Any], stored: Container[str]
) -> dict[str, Blob | Remote]:
    """Return the generated PDF entries of ``key`` that are not stored.

    With a usable public URL, ``<id>.pdf.url`` is always listed. A PDF that
    is not local and has a source is listed as ``pdf_fetch`` allows, unless
    a lasting failure of its last source withholds it; then
    ``<id>-pdf-unavailable.md`` says why. The OpenAlex source counts only
    when the fetcher holds its key.

    Args:
        mount: The mount.
        key: The canonical paper ID.
        record: Its S2 record.
        stored: The names of the stored files.

    Returns:
        The stand-ins by name.
    """
    chain = sources(record, openalex=mount.pdfs.content is not None)
    home = f"/papers/{key}/{key}"
    out: dict[str, Blob | Remote] = {}
    if found := source(record):
        out[f"{key}.pdf.url"] = Blob(shortcut(found[1]), home + ".pdf.url")
    if chain and f"{key}.pdf" not in stored:
        if entry := withheld(mount, key, chain[-1][1]):
            note = unavailable(key, entry, mount.settings.net.pdf_retry)
            out[f"{key}-pdf-unavailable.md"] = Blob(note, home + "-pdf-unavailable.md")
        elif fetchable(mount, key):
            out[f"{key}.pdf"] = Remote(key, chain, home + ".pdf")
    return {name: node for name, node in out.items() if name not in stored}
