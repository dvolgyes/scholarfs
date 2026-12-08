"""The Markdown file of one snippet hit."""

from typing import Any


def note(hit: dict[str, Any], link: str | None) -> str:
    """Return the passage, its section, kind and score, and its source paper.

    Args:
        hit: The flat record of ``passage``.
        link: The canonical directory of the resolved paper, or ``None``.

    Returns:
        The Markdown text.
    """
    quoted = "\n".join(f"> {line}" for line in str(hit.get("text") or "").splitlines())
    source = link or f"unresolved, corpus ID {hit.get('corpusId')}"
    rows = {
        "Section": hit.get("section"),
        "Kind": hit.get("kind"),
        "Score": hit.get("score"),
        "Year": hit.get("year"),
        "Paper": source,
    }
    facts = "".join(f"- {k}: {v}\n" for k, v in rows.items() if v is not None)
    return f"# {hit.get('title') or 'Untitled'}\n\n{quoted}\n\n{facts}"
