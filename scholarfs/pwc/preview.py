"""The text preview of a PwC record."""

from typing import Any

from scholarfs.pwc.listed import listed
from scholarfs.pwc.names import names


def preview(paper: dict[str, Any]) -> str:
    """Return Markdown with the title, authors, date, tags and links."""
    links = [f"<{paper[f]}>" for f in ("url", "pdf_url") if paper.get(f)]
    found = {"title": "Untitled", "published": "unknown", "arxiv_id": "none"} | {
        k: v for k, v in paper.items() if v
    }
    rows = [
        f"# {found['title']}",
        "",
        f"- Authors: {listed(paper.get('authors'))}",
        f"- Published: {found['published']}",
        f"- arXiv: {found['arxiv_id']}",
        f"- Tasks: {listed(names(paper.get('tasks')))}",
        f"- Methods: {listed(names(paper.get('methods')))}",
        f"- Links: {listed(links)}",
        f"- Papers with Code: <https://paperswithcode.co/paper/{paper['id']}>",
        "",
        "Source: Papers with Code MCP `get_paper_info`.",
    ]
    return "\n".join(rows) + "\n"
