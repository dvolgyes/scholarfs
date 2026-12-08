"""The ranks that the provider reports for one task."""

from typing import Any


def upstream(results: list[dict[str, Any]], task: str) -> dict[str, Any]:
    """Return the provider's rank of each row in task ``task``; ``None`` where absent."""
    return {
        r["key"]: next(
            (
                s.get("rank")
                for s in r["evaluation"].get("rank_scopes") or []
                if str(s.get("task_id")) == task
            ),
            None,
        )
        for r in results
    }
