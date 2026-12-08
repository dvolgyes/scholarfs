"""The manifest of one paper directory."""

import json
from typing import Any

from scholarfs.disk.exists import exists
from scholarfs.store.layout import Layout


def manifest(layout: Layout, key: str) -> dict[str, Any]:
    """Return the manifest of ``key``; an empty one when it is not saved."""
    index = layout.file(key, "-manifest.json")
    if exists(index):
        found: dict[str, Any] = json.loads(index.read_bytes())
        return found
    return {"paper_id": key, "assets": {}}
