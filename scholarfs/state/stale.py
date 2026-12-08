"""Schema 1 recommendation results, moved to the cache."""

from pathlib import Path
from typing import Any

from scholarfs.disk.dump import dump
from scholarfs.disk.replace import replace


def stale(root: Path, raw: dict[str, Any]) -> None:
    """Move each ``recommendations`` object of ``raw`` into the cache, marked stale.

    The objects sit at the top level by collection name, or inside each
    collection; both are removed from ``raw``.

    Args:
        root: The ``data/`` directory.
        raw: The parsed schema 1 object; changed in place.
    """
    top = raw.pop("recommendations", None) or {}
    for name, body in raw.get("collections", {}).items():
        found = body.pop("recommendations", None) or top.get(name)
        if found is None:
            continue
        sidecar = {
            "input_revision": None,
            "generated_at": found.get("generated_at"),
            "status": "stale",
            "ids": list(found.get("ids") or found.get("papers") or []),
            "dropped": [],
        }
        replace(root / "cache" / "recommendations" / f"{name}.json", dump(sidecar))
