"""The task scope of one evaluation row."""

from typing import Any


def scope(row: dict[str, Any]) -> str:
    """Return the task names of the rank scopes; the row task when there are none."""
    tasks = [s.get("task_name") or "?" for s in row.get("rank_scopes") or []]
    return ", ".join(tasks) or str(row.get("task") or "")
