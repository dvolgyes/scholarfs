"""``GET /graph/v1/paper/search/match``: the closest title."""

from typing import Any

from scholarfs.net.api import Api
from scholarfs.s2.fields import LISTED


def match(api: Api, title: str) -> list[dict[str, Any]]:
    """Return the closest title match as zero or one hit; a 404 means none."""
    params: dict[str, str | int] = {"query": title, "fields": LISTED}
    reply = api.call("GET", "/graph/v1/paper/search/match", params=params)
    return [] if reply.status == 404 else reply.items()[:1]
