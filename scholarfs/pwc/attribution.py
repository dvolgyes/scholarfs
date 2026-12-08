"""Whether a leaderboard row belongs to a task."""

from typing import Any


def attribution(row: dict[str, Any], task: str) -> str:
    """Return ``own``, ``other`` or ``unclear`` for task ID ``task``.

    Only a row whose rank scopes name this task alone is its own. A row
    that names it among others, or names no task, is unclear; a row that
    names only other tasks is not this task's.
    """
    tasks = {str(s.get("task_id")) for s in row.get("rank_scopes") or []}
    if tasks == {task}:
        return "own"
    return "unclear" if task in tasks or not tasks else "other"
