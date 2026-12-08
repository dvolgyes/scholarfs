"""The upstream edition that arrives after the reader selected a copy."""

from collections.abc import Mapping
from pathlib import Path

from scholarfs.disk.exists import exists
from scholarfs.disk.sync import sync
from scholarfs.pdf.measure import measure
from scholarfs.store.layout import Layout
from scholarfs.store.note import note
from scholarfs.store.version import version


def alternate(
    layout: Layout, final: Path, staged: Path, record: Mapping[str, object]
) -> None:
    """Keep ``staged`` in ``versions/`` when its bytes differ from ``final``.

    The selected document stays. Bytes equal to it, or to a kept version,
    are dropped, and the record of the kept version stays. The caller
    serializes the updates of the paper.

    Args:
        layout: The library paths.
        final: The selected document.
        staged: The downloaded edition, on the volume of ``final``.
        record: The manifest entry of the download, with its ``sha256``.
    """
    digest = str(record["sha256"])
    kept = version(final, digest)
    if exists(kept) or measure(final).digest == digest:
        return
    kept.parent.mkdir(exist_ok=True)
    staged.replace(kept)
    sync(kept.parent)
    note(layout, final.parent.name, f"versions/{kept.name}", record)
