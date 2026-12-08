"""The complete Markdown rendition of a PwC paper."""

from errno import EIO

from scholarfs.pwc.client import Client
from scholarfs.pwc.failure import PwcError

CHUNKS = 64


def rendition(client: Client, key: str) -> str:
    """Return every chunk of one rendition of ``key``, joined.

    The cursor carries the rendition; a chunk of another paper, a chunk
    without text, a truncated chunk without a cursor, or more than 64
    chunks fails, so a partial text is never returned.

    Args:
        client: The MCP client.
        key: The PwC catalog ID.

    Returns:
        The Markdown.

    Raises:
        PwcError: ``EIO`` when the chunks do not end.
    """
    parts: list[str] = []
    papers: set[str] = set()
    arguments: dict[str, object] = {"paper": key}
    for _ in range(CHUNKS):
        found = client.call("read_paper", arguments)
        papers.add(str(found.get("paper")))
        if len(papers) > 1 or not isinstance(found.get("markdown"), str):
            break
        parts.append(found["markdown"])
        if not found.get("truncated"):
            return "".join(parts)
        if not (cursor := found.get("next_cursor")):
            break
        arguments = {"paper": key, "cursor": cursor}
    detail = {"stage": "call", "method": "tools/call", "tool": "read_paper"}
    raise PwcError(EIO, f"read_paper {key}: the rendition did not end", detail)
