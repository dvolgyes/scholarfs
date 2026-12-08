"""The scratch files staged for one reader directory."""

from pathlib import Path

from scholarfs.disk.isdir import isdir
from scholarfs.disk.isfile import isfile
from scholarfs.disk.islink import islink
from scholarfs.nodes.disk import Disk
from scholarfs.nodes.folder import Child


def staging(stage: Path | None, home: str) -> dict[str, Child]:
    """Return the scratch files in ``stage`` as writable files of ``home``.

    Only regular files show; a staged directory or link does not.

    Args:
        stage: The staging directory; ``None`` or an absent one holds none.
        home: The mount path of the reader directory.

    Returns:
        The files by name.
    """
    if stage is None or not isdir(stage):
        return {}
    return {
        item.name: Disk(item, f"{home}/{item.name}", writable=True)
        for item in sorted(stage.iterdir())
        if isfile(item) and not islink(item)
    }
