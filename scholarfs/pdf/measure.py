"""The size, digest and edges of a stored file."""

import hashlib
from pathlib import Path

from scholarfs.pdf.spool import HEAD, TAIL
from scholarfs.pdf.spooled import Spooled


def measure(file: Path) -> Spooled:
    """Return what the document checks need of ``file``, read once to its end."""
    with file.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        size = stream.tell()
        stream.seek(0)
        head = stream.read(HEAD)
        stream.seek(max(size - TAIL, 0))
        tail = stream.read()
    return Spooled(size, digest, head, tail)
