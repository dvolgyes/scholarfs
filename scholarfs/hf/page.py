"""The Hub Markdown rendition of a paper."""

from errno import EIO
from typing import Any

from scholarfs.errors import FsError
from scholarfs.hf.classify import classify
from scholarfs.hf.encoded import encoded
from scholarfs.net.api import Api


def page(api: Api, base: str) -> dict[str, Any]:
    """Return the ``/papers/<base>.md`` text and its class; one request.

    Args:
        api: The Hub client.
        base: An arXiv ID without a version.

    Returns:
        ``text`` (``None`` for a 404), ``classification``, ``url_source``
        and ``edition``.

    Raises:
        FsError: ``EIO`` for an answer that is neither text nor a 404.
    """
    reply = api.call("GET", f"/papers/{encoded(base)}.md", text=True)
    if reply.status == 404:
        return {
            "text": None,
            "classification": "missing",
            "url_source": None,
            "edition": None,
        }
    if reply.status != 200 or not isinstance(reply.data, str):
        raise FsError(EIO, f"GET /papers/{base}.md: HTTP {reply.status}")
    return {"text": reply.data} | classify(reply.data, base)
