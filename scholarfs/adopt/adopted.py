"""The manifest changes that one directly edited file needs."""

from collections.abc import Mapping
from pathlib import Path

from scholarfs.adopt.drifted import drifted
from scholarfs.adopt.media import DOCUMENTS, SNAPSHOTS
from scholarfs.disk.sync import sync
from scholarfs.store.asset import Asset
from scholarfs.store.layout import Layout
from scholarfs.store.observed import observed
from scholarfs.store.version import version


def adopted(
    layout: Layout, file: Path, record: Mapping[str, object], at: str
) -> dict[str, dict[str, object] | None]:
    """Return the records to set, or to drop as ``None``, for the bytes of ``file``.

    Unchanged bytes need nothing, and the same bytes with a new time need
    only that time. Other bytes of a document become a user version. Other
    bytes of a snapshot move to ``versions/`` as a user version, and the
    snapshot loses its record, so that it is rebuilt.

    Args:
        layout: The library paths.
        file: A document or snapshot in a paper directory.
        record: Its manifest record; empty when it has none.
        at: The time of the adoption, as ``stamp`` writes it.

    Returns:
        The changes, by name relative to the paper directory.
    """
    digest = drifted(file, record)
    if digest is None:
        return {}
    if digest == record.get("sha256"):
        return {file.name: observed(file, record)}
    suffix = file.name.removeprefix(file.parent.name)
    media = (DOCUMENTS | SNAPSHOTS)[suffix]
    asset = Asset("user", str(file.relative_to(layout.data)), at, media)
    entry = asset.entry(file.stat().st_size, digest)
    if suffix in DOCUMENTS:
        return {file.name: observed(file, entry)}
    kept = version(file, digest)
    kept.parent.mkdir(exist_ok=True)
    file.replace(kept)
    sync(kept.parent)
    return {file.name: None, f"versions/{kept.name}": entry}
