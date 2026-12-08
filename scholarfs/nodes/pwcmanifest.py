"""The manifest of a PwC paper directory."""

from datetime import UTC, datetime
from types import MappingProxyType
from typing import Any

from scholarfs.disk.exists import exists
from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.mount import Mount
from scholarfs.pwc.saved import saved

SOURCES = MappingProxyType(
    {
        "record.json": "mcp:get_paper_info",
        "evaluations.json": "mcp:get_paper_evaluations",
        "lineage.json": "mcp:get_paper_lineage",
        "related.json": "mcp:get_related_papers",
        "content.md": "mcp:read_paper",
    }
)


def pwcmanifest(mount: Mount, key: str) -> dict[str, Any]:
    """Return the cached observations of ``key``, their sources and fetch times.

    A file that is not cached yet is absent.
    """
    base = equipped(mount).places.paper(key)
    found: dict[str, Any] = {}
    for name, source in SOURCES.items():
        path = base / name
        if not exists(path):
            continue
        snapshot = saved(path)
        when = datetime.fromtimestamp(path.stat().st_mtime, UTC).isoformat()
        found[name] = {
            "source": source,
            "fetched": snapshot.fetched if snapshot else when,
        }
    return {
        "pwc_id": key,
        "cache": f"data/providers/paperswithcode.co/papers/{key}",
        "assets": found,
    }
