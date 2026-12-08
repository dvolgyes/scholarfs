"""The Markdown rendition of S2 extracted text."""

from scholarfs.disk.exists import exists
from scholarfs.disk.replace import replace
from scholarfs.store.asset import Asset
from scholarfs.store.layout import Layout
from scholarfs.store.manifest import manifest
from scholarfs.store.note import note

ORIGIN = "semantic-scholar"
RENDERER = "scholarfs-text/1"


def transcribe(layout: Layout, key: str, text: str, source: Asset) -> None:
    """Write ``text`` as ``<id>-content.md``, unless other Markdown is there.

    Markdown that the reader selected, or that has no record, comes first,
    and the response stays in ``source/``. The record names the input,
    its digest and the renderer. The caller serializes the updates of
    the paper.

    Args:
        layout: The library paths.
        key: The canonical paper ID.
        text: The extracted text of the full-document response.
        source: The asset of the saved response; its record gives the digest.
    """
    final = layout.file(key, "-content.md")
    held = manifest(layout, key)["assets"].get(final.name) or {}
    if exists(final) and held.get("origin") != ORIGIN:
        return
    data = (text if text.endswith("\n") else text + "\n").encode()
    if exists(final) and final.read_bytes() == data:
        return
    replace(final, data)
    response = layout.document(key)
    origin = Asset(
        ORIGIN, f"source/{response.name}", source.at, "text/markdown", source.notice
    )
    derived = {
        "input_sha256": source.record(response.read_bytes())["sha256"],
        "renderer": RENDERER,
    }
    note(layout, key, final.name, origin.record(data) | derived)
