"""A manifest record with the modification time of the bytes it describes."""

from collections.abc import Mapping
from pathlib import Path

from scholarfs.disk.isfile import isfile


def observed(file: Path, record: Mapping[str, object]) -> dict[str, object]:
    """Return ``record`` with the ``mtime_ns`` of ``file`` when it holds bytes.

    A record without a digest, or of a missing file, gets no time. At
    mount, a file whose size and time match its record is not read again.
    """
    if record.get("sha256") is None or not isfile(file):
        return dict(record)
    return dict(record) | {"mtime_ns": file.stat().st_mtime_ns}
