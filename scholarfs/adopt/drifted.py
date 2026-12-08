"""The check of a stored file against its manifest record."""

import hashlib
from collections.abc import Mapping
from pathlib import Path


def drifted(file: Path, record: Mapping[str, object]) -> str | None:
    """Return the SHA-256 of ``file`` when its size or time differs from ``record``.

    A file whose size and ``mtime_ns`` both match is not read, and the
    result is ``None``.
    """
    info = file.stat()
    if (record.get("size_bytes"), record.get("mtime_ns")) == (
        info.st_size,
        info.st_mtime_ns,
    ):
        return None
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()
