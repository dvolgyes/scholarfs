"""The generated stand-ins for the missing files of a paper directory."""

from collections.abc import Container

from scholarfs.graph.cited import cited
from scholarfs.nodes.blob import Blob
from scholarfs.nodes.fetchable import fetchable
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.remote import Remote
from scholarfs.store.known import known
from scholarfs.store.snapshots import snapshots


def standins(
    mount: Mount, key: str, stored: Container[str]
) -> dict[str, Blob | Remote]:
    """Return a stand-in for each generated file of ``key`` that is not stored.

    A snapshot is generated from the stub with the bytes that ``save``
    would write, and ``<id>-references.bib`` from the saved pages of
    references. A PDF is listed from its URL as ``pdf_fetch`` allows.

    Args:
        mount: The mount.
        key: The canonical paper ID.
        stored: The names of the stored files.

    Returns:
        The stand-ins by name.
    """
    home = f"/papers/{key}/"
    found: dict[str, Blob | Remote] = {}
    bib = key + "-references.bib"
    if bib not in stored and (listed := cited(mount.layout, key)) is not None:
        found[bib] = Blob(listed, home + bib)
    if record := known(mount.layout, key):
        for suffix, (data, _) in snapshots(record).items():
            if key + suffix not in stored:
                found[key + suffix] = Blob(data, home + key + suffix)
        if key + ".pdf" not in stored and (remote := fetchable(mount, key, record)):
            found[key + ".pdf"] = remote
    return found
