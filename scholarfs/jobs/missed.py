"""The manifest record of a fetch that saved nothing."""

from collections.abc import Mapping
from pathlib import Path

from scholarfs.disk.exists import exists
from scholarfs.nodes.mount import Mount
from scholarfs.store.note import note


def missed(mount: Mount, key: str, path: Path, record: Mapping[str, object]) -> None:
    """Record a failed fetch of ``path`` of ``key``, unless a last good file exists.

    A last good file keeps its record, as the PDF fetcher does.

    Args:
        mount: The mount.
        key: The canonical paper ID.
        path: The file, inside the directory of ``key``.
        record: The failure record, from ``Asset.failure``.
    """
    name = path.relative_to(mount.layout.papers / key).as_posix()
    with mount.locks[key]:
        if not exists(path):
            note(mount.layout, key, name, record)
