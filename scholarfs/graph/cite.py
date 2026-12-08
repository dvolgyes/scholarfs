"""The stored ``<id>-references.bib`` of a paper."""

from scholarfs.disk.exists import exists
from scholarfs.disk.replace import replace
from scholarfs.graph.cited import cited
from scholarfs.store.asset import Asset
from scholarfs.store.layout import Layout
from scholarfs.store.note import note
from scholarfs.store.save import SOURCE

MEDIA = "application/x-bibtex"


def cite(layout: Layout, key: str, at: str) -> None:
    """Write the bibliography of the saved references when its bytes change.

    Nothing is written before a page is saved. The caller serializes the
    updates of the paper.

    Args:
        layout: The library paths.
        key: The canonical paper ID.
        at: The acquisition time, as ``stamp`` writes it.
    """
    data = cited(layout, key)
    path = layout.file(key, "-references.bib")
    if data is None or (exists(path) and path.read_bytes() == data):
        return
    replace(path, data)
    asset = Asset("semantic-scholar", f"{SOURCE}{key}/references", at, MEDIA)
    note(layout, key, path.name, asset.record(data))
