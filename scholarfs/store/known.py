"""The saved stub record of a paper."""

import json
from typing import Any

from scholarfs.disk.exists import exists
from scholarfs.names.entry import S2_ID
from scholarfs.store.layout import Layout


def known(layout: Layout, key: str) -> dict[str, Any] | None:
    """Return the stub of ``key``; ``None`` when absent or ``key`` is malformed."""
    if not S2_ID.fullmatch(key):
        return None
    path = layout.stub(key)
    return json.loads(path.read_bytes()) if exists(path) else None
