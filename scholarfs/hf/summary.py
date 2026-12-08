"""The ``hf-<arxiv id>-ai-summary.md`` content of a Hub paper."""

from typing import Any


def summary(record: dict[str, Any]) -> str | None:
    """Return the Hub's AI-generated summary and keywords, labelled with their model.

    Args:
        record: The verified Hub paper record.

    Returns:
        The Markdown text; ``None`` when the record has no summary.
    """
    text = record.get("ai_summary")
    if not isinstance(text, str) or not text.strip():
        return None
    words = [w for w in record.get("ai_keywords") or [] if isinstance(w, str)]
    lines = [
        f"# AI-generated summary: {' '.join(str(record.get('title')).split())}",
        "",
        f"> Generated on Hugging Face by `{record.get('ai_summary_model')}`. "
        "It is not the paper's abstract.",
        "",
        " ".join(text.split()),
        *(["", f"Keywords (AI-generated): {', '.join(words)}"] if words else []),
    ]
    return "\n".join(lines) + "\n"
