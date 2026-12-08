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


def pdfentries(
    mount: Mount, key: str, record: Mapping[str, Any], stored: Container[str]
) -> dict[str, Blob | Remote]:
    """Return the generated PDF entries of ``key`` that are not stored.

    With a usable URL, ``<id>.pdf.url`` is always listed. A PDF that is
    not local is listed as ``pdf_fetch`` allows, unless a lasting failure
    withholds it; then ``<id>-pdf-unavailable.md`` says why.

    Args:
        mount: The mount.
        key: The canonical paper ID.
        record: Its S2 record.
        stored: The names of the stored files.

    Returns:
        The stand-ins by name.
    """
    found = source(record)
    if found is None:
        return {}
    origin, url = found
    home = f"/papers/{key}/{key}"
    out: dict[str, Blob | Remote] = {
        f"{key}.pdf.url": Blob(shortcut(url), home + ".pdf.url")
    }
    if f"{key}.pdf" not in stored:
        if entry := withheld(mount, key, url):
            note = unavailable(key, entry, mount.settings.net.pdf_retry)
            out[f"{key}-pdf-unavailable.md"] = Blob(note, home + "-pdf-unavailable.md")
        elif fetchable(mount, key):
            out[f"{key}.pdf"] = Remote(key, origin, url, home + ".pdf")
    return {name: node for name, node in out.items() if name not in stored}
