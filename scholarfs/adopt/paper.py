"""The adoption of the direct edits of one paper directory."""

from scholarfs.adopt.adopted import adopted
from scholarfs.adopt.media import DOCUMENTS, SNAPSHOTS
from scholarfs.disk.dump import dump
from scholarfs.disk.isfile import isfile
from scholarfs.disk.replace import replace
from scholarfs.store.known import known
from scholarfs.store.layout import Layout
from scholarfs.store.manifest import manifest
from scholarfs.store.save import save


def paper(layout: Layout, key: str, at: str) -> list[str]:
    """Bring the manifest of ``key`` in line with its documents and snapshots.

    An edited snapshot is rebuilt from the saved stub record, without a
    request; without a stub it stays absent until its job runs. Files that
    are absent keep their records.

    Args:
        layout: The library paths.
        key: The canonical paper ID.
        at: The time of the adoption, as ``stamp`` writes it.

    Returns:
        The names whose records changed.
    """
    found = manifest(layout, key)
    assets = found["assets"]
    changes: dict[str, dict[str, object] | None] = {}
    for suffix in DOCUMENTS | SNAPSHOTS:
        file = layout.file(key, suffix)
        if isfile(file):
            changes |= adopted(layout, file, assets.get(file.name) or {}, at)
    for name, record in changes.items():
        if record is None:
            assets.pop(name, None)
        else:
            assets[name] = record
    if changes:
        replace(layout.file(key, "-manifest.json"), dump(found))
    if None in changes.values() and (record := known(layout, key)):
        save(layout, record, at=at)
    return sorted(changes)
