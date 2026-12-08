"""The abstract file of a PwC record."""

from typing import Any


def abstract(paper: dict[str, Any]) -> str:
    """Return Markdown with the title and the abstract, or a note that it is absent."""
    text = (paper.get("abstract") or "").strip() or "_No abstract in the PwC record._"
    return f"# {paper.get('title') or 'Untitled'}\n\n{text}\n"
