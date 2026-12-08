"""A bounded copy of a response body into a staged file."""

import hashlib
from collections.abc import Callable, Iterable
from errno import EFBIG, EIO
from typing import BinaryIO

from scholarfs.errors import FsError
from scholarfs.pdf.spooled import Spooled

HEAD = 5
TAIL = 1024


def spool(
    chunks: Iterable[bytes], out: BinaryIO, *, limit: int, expired: Callable[[], bool]
) -> Spooled:
    """Write ``chunks`` to ``out`` and return what the PDF check needs.

    Args:
        chunks: The body.
        out: The staged file.
        limit: The most bytes accepted.
        expired: Whether the download has run out of time.

    Returns:
        The size, digest, head and tail of the body.

    Raises:
        FsError: ``EFBIG`` past ``limit``; ``EIO`` when the time runs out.
    """
    digest = hashlib.sha256()
    size = 0
    head = tail = b""
    for chunk in chunks:
        if expired():
            raise FsError(EIO, "the download ran past pdf_timeout")
        size += len(chunk)
        if size > limit:
            raise FsError(EFBIG, f"the download passed pdf_max_bytes ({limit})")
        out.write(chunk)
        digest.update(chunk)
        if len(head) < HEAD:
            head = (head + chunk)[:HEAD]
        tail = (tail + chunk)[-TAIL:]
    return Spooled(size, digest.hexdigest(), head, tail)
