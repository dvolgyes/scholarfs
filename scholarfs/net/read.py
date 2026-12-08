"""A bounded read of a streamed response body."""

import httpx2


def read(response: httpx2.Response, limit: int) -> bytes | None:
    """Return the decoded body, or ``None`` when it grows past ``limit`` bytes.

    The bound applies after decompression, so it also stops a compression
    bomb.
    """
    chunks: list[bytes] = []
    size = 0
    for chunk in response.iter_bytes():
        size += len(chunk)
        if size > limit:
            return None
        chunks.append(chunk)
    return b"".join(chunks)
