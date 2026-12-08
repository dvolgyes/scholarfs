"""The one-way migration of ``library.json`` from schema 1 to schema 2."""

import json
from pathlib import Path
from typing import Any

from scholarfs.disk.append import append
from scholarfs.disk.dump import dump
from scholarfs.disk.exists import exists
from scholarfs.disk.replace import replace
from scholarfs.state.encode import SCHEMA
from scholarfs.state.stale import stale


def migrate(root: Path, raw: dict[str, Any]) -> dict[str, Any]:
    """Convert a schema 1 ``library.json`` object and write the result.

    The ``history`` array becomes ``history.jsonl``, with revision ``n`` for
    the ``n``-th event. A log that exists already is kept, so a migration
    repeated after a crash writes no event twice. ``reading`` and each
    collection's ``seen`` stay in place.

    Args:
        root: The ``data/`` directory.
        raw: The parsed schema 1 object; changed in place.

    Returns:
        The schema 2 object.
    """
    rows = [
        {**row, "id": row.get("id", n), "revision": n}
        for n, row in enumerate(raw.pop("history", None) or [], 1)
    ]
    log = root / "history.jsonl"
    if rows and not exists(log):
        append(log, [json.dumps(r, ensure_ascii=False).encode() + b"\n" for r in rows])
    stale(root, raw)
    raw["schema_version"] = SCHEMA
    raw["revision"] = len(rows)
    raw["last_event_id"] = max((int(r["id"]) for r in rows), default=0)
    raw.setdefault("aliases", {})
    replace(root / "library.json", dump(raw))
    return raw
