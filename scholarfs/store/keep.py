"""Stub records of papers that a listing or a lookup returned."""

import json
from collections.abc import Iterable, Mapping
from typing import Any

from loguru import logger

from scholarfs.disk.dump import dump
from scholarfs.disk.exists import exists
from scholarfs.disk.replace import replace
from scholarfs.names.entry import S2_ID
from scholarfs.store.layout import Layout


def keep(layout: Layout, records: Iterable[Mapping[str, Any]]) -> list[str]:
    """Merge each record into its stub in ``data/graph/papers/``.

    Fields absent from a new record keep their saved values, so a search
    hit never erases details from an earlier batch lookup. A record without
    a well-formed ``paperId`` is skipped with a warning.

    Args:
        layout: The library paths.
        records: S2 paper records.

    Returns:
        The IDs kept, in input order.
    """
    kept = []
    for record in records:
        key = record.get("paperId")
        if not isinstance(key, str) or not S2_ID.fullmatch(key):
            logger.warning("skipped a paper record without a valid paperId")
            continue
        path = layout.stub(key)
        old = json.loads(path.read_bytes()) if exists(path) else {}
        new = old | dict(record)
        if new != old:
            replace(path, dump(new))
        kept.append(key)
    return kept
