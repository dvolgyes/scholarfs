"""The durable PwC-S2 match index (``matches.json``)."""

import json
import threading
from pathlib import Path
from typing import Any

from scholarfs.disk.dump import dump
from scholarfs.disk.exists import exists
from scholarfs.disk.replace import replace

type Row = dict[str, Any]


class Matches:
    """One file holds both link directions, so one write commits both.

    A row has ``pwc``, ``s2``, ``arxiv``, ``state`` (``pending``,
    ``matched``, ``no_match`` or ``conflict``), ``evidence`` and
    ``checked``. A row from the S2 side without a PwC record has
    ``pwc=None``.

    :ivar path: The index file.
    :ivar lock: Serializes the read-modify-write of the file.
    """

    path: Path
    lock: threading.Lock

    def __init__(self, path: Path) -> None:
        """Use the index at ``path``; it need not exist yet."""
        self.path = path
        self.lock = threading.Lock()

    def rows(self) -> list[Row]:
        """Return every row."""
        if not exists(self.path):
            return []
        found: list[Row] = json.loads(self.path.read_bytes()).get("matches", [])
        return found

    def pwc(self, key: str) -> Row | None:
        """Return the row of the PwC record ``key``."""
        return next((r for r in self.rows() if r["pwc"] == key), None)

    def s2(self, key: str) -> Row | None:
        """Return the row of the S2 paper ``key``, a match first."""
        found = [r for r in self.rows() if r["s2"] == key]
        return next((r for r in found if r["state"] == "matched"), None) or next(
            iter(found), None
        )

    def put(self, row: Row) -> Row:
        """Save ``row`` in place of the rows of the same PwC record or S2 paper.

        A row without a PwC record replaces only another such row of its
        S2 paper.

        Args:
            row: The new row.

        Returns:
            The row.
        """
        with self.lock:
            kept = [r for r in self.rows() if not self.same(r, row)]
            replace(self.path, dump({"matches": [*kept, row]}))
        return row

    @staticmethod
    def same(old: Row, new: Row) -> bool:
        """Return whether ``new`` supersedes ``old``."""
        if new["pwc"] is not None:
            return old["pwc"] == new["pwc"] or (
                old["pwc"] is None and old["s2"] == new["s2"]
            )
        return old["pwc"] is None and old["s2"] == new["s2"]
