"""The manifest records of a newly selected document."""

from collections.abc import Mapping
from pathlib import Path

from scholarfs.disk.dump import dump
from scholarfs.disk.replace import replace
from scholarfs.store.layout import Layout
from scholarfs.store.manifest import manifest
from scholarfs.store.observed import observed
from scholarfs.store.version import version


def shelve(
    layout: Layout, final: Path, record: Mapping[str, object], *, held: str | None
) -> None:
    """Record ``record`` for ``final`` and move the previous record to its version.

    The previous record follows the bytes it describes, with SHA-256
    ``held``, into ``versions/``. The record of a version selected again
    goes, as its file has. The caller serializes the updates of one paper.

    Args:
        layout: The library paths.
        final: The selected document.
        record: Its new record.
        held: The digest of the bytes it held; ``None`` when it was absent.
    """
    key = final.parent.name
    found = manifest(layout, key)
    assets = found["assets"]
    old = assets.pop(final.name, None)
    if held is not None and old is not None and old.get("sha256") == held:
        assets[f"versions/{version(final, held).name}"] = old
    assets.pop(f"versions/{version(final, str(record['sha256'])).name}", None)
    assets[final.name] = observed(final, record)
    replace(layout.file(key, "-manifest.json"), dump(found))
