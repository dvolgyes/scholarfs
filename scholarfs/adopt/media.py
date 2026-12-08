"""The media types of the documents and the managed snapshots of a paper."""

from types import MappingProxyType

DOCUMENTS = MappingProxyType(
    {".pdf": "application/pdf", "-content.md": "text/markdown"}
)
SNAPSHOTS = MappingProxyType(
    {
        "-metadata.json": "application/json",
        ".bib": "application/x-bibtex",
        "-abstract.md": "text/markdown",
    }
)
