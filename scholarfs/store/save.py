"""The managed snapshots of one paper (D6)."""

import json
from collections.abc import Mapping
from typing import Any

from scholarfs.bib.render import render
from scholarfs.disk.dump import dump
from scholarfs.disk.replace import replace
from scholarfs.store.abstract import abstract
from scholarfs.store.asset import Asset
from scholarfs.store.layout import Layout
from scholarfs.store.metadata import metadata

SOURCE = "https://api.semanticscholar.org/graph/v1/paper/"


def save(layout: Layout, record: Mapping[str, Any], *, at: str) -> list[str]:
    """Write the metadata, abstract and BibTeX snapshots of a paper.

    Each file is replaced atomically, and only when its bytes change; the
    manifest records every file written. An abstract that S2 no longer
    supplies keeps its last good file.

    Args:
        layout: The library paths.
        record: An S2 paper record with a canonical ``paperId``.
        at: The acquisition time, as ``stamp`` writes it.

    Returns:
        The names of the files written.
    """
    key = Layout.check(record["paperId"])
    files = {
        "-metadata.json": (dump(metadata(record)), "application/json"),
        ".bib": (render(record).encode(), "application/x-bibtex"),
    }
    if text := abstract(record):
        files["-abstract.md"] = (text.encode(), "text/markdown")
    index = layout.file(key, "-manifest.json")
    manifest: dict[str, Any] = (
        json.loads(index.read_bytes())
        if index.exists()
        else {"paper_id": key, "assets": {}}
    )
    written = []
    for suffix, (data, media) in files.items():
        path = layout.file(key, suffix)
        if path.exists() and path.read_bytes() == data:
            continue
        replace(path, data)
        manifest["assets"][path.name] = Asset(
            "semantic-scholar", SOURCE + key, at, media
        ).record(data)
        written.append(path.name)
    if written:
        replace(index, dump(manifest))
    return written
