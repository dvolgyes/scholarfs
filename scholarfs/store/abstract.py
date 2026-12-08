"""The content of ``<id>-abstract.md``."""

from collections.abc import Mapping
from typing import Any


def abstract(record: Mapping[str, Any]) -> str | None:
    """Return the abstract as Markdown under the title; ``None`` without one."""
    text = (record.get("abstract") or "").strip()
    if not text:
        return None
    title = " ".join((record.get("title") or "Untitled").split())
    return f"# {title}\n\n{text}\n\nSource: Semantic Scholar.\n"
