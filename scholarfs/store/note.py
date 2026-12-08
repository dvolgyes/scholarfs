"""One record of a paper manifest, replaced on disk."""

from collections.abc import Mapping

from scholarfs.disk.dump import dump
from scholarfs.disk.replace import replace
from scholarfs.store.layout import Layout
from scholarfs.store.manifest import manifest
from scholarfs.store.observed import observed


def note(layout: Layout, key: str, name: str, record: Mapping[str, object]) -> None:
    """Set the manifest record of the file ``name`` of ``key``.

    The caller serializes the updates of one paper.
    """
    found = manifest(layout, key)
    found["assets"][name] = observed(layout.papers / key / name, record)
    replace(layout.file(key, "-manifest.json"), dump(found))
