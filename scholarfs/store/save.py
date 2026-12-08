"""The managed snapshots of one paper (D6)."""

from collections.abc import Mapping
from typing import Any

from scholarfs.disk.dump import dump
from scholarfs.disk.exists import exists
from scholarfs.disk.replace import replace
from scholarfs.store.asset import Asset
from scholarfs.store.layout import Layout
from scholarfs.store.manifest import manifest as load
from scholarfs.store.observed import observed
from scholarfs.store.snapshots import snapshots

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
    files = snapshots(record)
    index = layout.file(key, "-manifest.json")
    manifest = load(layout, key)
    written = []
    for suffix, (data, media) in files.items():
        path = layout.file(key, suffix)
        if exists(path) and path.read_bytes() == data:
            continue
        replace(path, data)
        asset = Asset("semantic-scholar", SOURCE + key, at, media)
        manifest["assets"][path.name] = observed(path, asset.record(data))
        written.append(path.name)
    if written:
        replace(index, dump(manifest))
    return written
