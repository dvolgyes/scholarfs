"""The bytes of the managed snapshots of one paper record."""

from collections.abc import Mapping
from typing import Any

from scholarfs.bib.render import render
from scholarfs.disk.dump import dump
from scholarfs.store.abstract import abstract
from scholarfs.store.metadata import metadata


def snapshots(record: Mapping[str, Any]) -> dict[str, tuple[bytes, str]]:
    """Return the bytes and media type of each snapshot, by name suffix.

    ``-metadata.json`` and ``.bib`` are always present; ``-abstract.md``
    only when the record has an abstract.
    """
    files = {
        "-metadata.json": (dump(metadata(record)), "application/json"),
        ".bib": (render(record).encode(), "application/x-bibtex"),
    }
    if text := abstract(record):
        files["-abstract.md"] = (text.encode(), "text/markdown")
    return files
