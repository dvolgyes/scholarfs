"""The manifest record of a PDF that no source offers."""

from collections.abc import Mapping
from typing import Any

from scholarfs.disk.exists import exists
from scholarfs.pdf.source import source
from scholarfs.store.asset import Asset
from scholarfs.store.layout import Layout
from scholarfs.store.manifest import manifest
from scholarfs.store.note import note
from scholarfs.store.save import SOURCE

REASON = "S2 lists no usable open-access PDF and no arXiv identifier"


def sourceless(layout: Layout, record: Mapping[str, Any], at: str) -> None:
    """Record ``<id>.pdf`` as unavailable when ``record`` offers no PDF source.

    A local PDF, or an earlier record of the PDF, stays. The caller
    serializes the updates of the paper.

    Args:
        layout: The library paths.
        record: An S2 paper record with a canonical ``paperId``.
        at: The time of the record, as ``stamp`` writes it.
    """
    key = Layout.check(record["paperId"])
    name = f"{key}.pdf"
    if source(record) or exists(layout.file(key, ".pdf")):
        return
    if name not in manifest(layout, key)["assets"]:
        asset = Asset("semantic-scholar", SOURCE + key, at, "application/pdf")
        note(layout, key, name, asset.failure("unavailable", REASON))
