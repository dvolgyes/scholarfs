"""The pages of one ``get_benchmark`` leaderboard."""

from errno import EIO
from typing import Any

from scholarfs.errors import FsError
from scholarfs.pwc.client import Client
from scholarfs.pwc.failure import PwcError
from scholarfs.pwc.pages import CAP, LIMIT


def benchpages(
    client: Client, key: str, *, cap: int = CAP
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return the pages that could be read and why the traversal stopped early.

    Page 1 must name ``key``. A later page that fails, a cap, or a
    ``next_page`` that does not advance ends the traversal with a reason,
    so the pages read so far remain evidence.

    Args:
        client: The MCP client.
        key: The dataset catalog ID.
        cap: The most pages to read.

    Returns:
        The pages and the reasons; no reason means the last page ended the list.

    Raises:
        PwcError: ``EIO`` when page 1 describes another benchmark.
    """
    found = [
        client.call("get_benchmark", {"benchmark": key, "page": 1, "limit": LIMIT})
    ]
    if str((found[0].get("benchmark") or {}).get("id")) != key:
        detail = {"stage": "call", "tool": "get_benchmark", "page": 1}
        raise PwcError(EIO, f"get_benchmark {key}: another benchmark", detail)
    while (after := found[-1].get("next_page")) is not None:
        if after != len(found) + 1 or after > cap:
            return found, [
                {"tool": "get_benchmark", "page": after, "reason": "cap or no progress"}
            ]
        try:
            found.append(
                client.call(
                    "get_benchmark", {"benchmark": key, "page": after, "limit": LIMIT}
                )
            )
        except FsError as error:
            return found, [
                {
                    "tool": "get_benchmark",
                    "page": after,
                    "errno": error.code,
                    "reason": error.message,
                }
            ]
    return found, []
