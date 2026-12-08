"""The description of a PwC dataset."""

from typing import Any

LINKS = (
    ("url", "Homepage"),
    ("hf_url", "Hugging Face"),
    ("paper_url", "Introducing paper"),
)


def datasetabout(info: dict[str, Any]) -> str:
    """Return Markdown with the name, split, description, links and source."""
    rows = [
        f"# {info.get('full_name') or info.get('name') or info.get('slug')}",
        "",
        *([f"Split: {info['split']}", ""] if info.get("split") else []),
        str(info.get("description") or "No description."),
        "",
        *(f"- {label}: <{info[field]}>" for field, label in LINKS if info.get(field)),
        "",
        "Source: Papers with Code MCP `list_benchmarks`; "
        f"<https://paperswithcode.co/benchmark/{info.get('slug')}>.",
    ]
    return "\n".join(rows) + "\n"
