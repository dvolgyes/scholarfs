"""The declared length of a PDF response."""

from errno import EFBIG, EIO

import httpx2

from scholarfs.errors import FsError


def length(fields: httpx2.Headers, host: str, limit: int) -> int | None:
    """Return the declared body length; ``None`` when the response declares none.

    Args:
        fields: The response headers.
        host: The host, for the error message.
        limit: The most bytes accepted.

    Returns:
        The ``Content-Length``, which counts the body bytes.

    Raises:
        FsError: ``EIO`` for an encoded body, whose length is not the PDF's;
            ``EFBIG`` for a declared length past ``limit``.
    """
    if fields.get("content-encoding", "identity") != "identity":
        raise FsError(EIO, f"{host}: an encoded body")
    text = fields.get("content-length")
    declared = int(text) if text and text.isdigit() else None
    if declared is not None and declared > limit:
        raise FsError(EFBIG, f"{host}: {declared} bytes declared")
    return declared
