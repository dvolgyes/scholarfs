"""The ``hf-<arxiv id>-links.md`` content of a Hub paper."""

from typing import Any

from scholarfs.hf.encoded import encoded
from scholarfs.hf.kinds import KINDS
from scholarfs.hf.linked import linked
from scholarfs.hf.weblink import weblink

PAGES = (("projectPage", "Project page"), ("githubRepo", "GitHub repository"))


def linkmd(record: dict[str, Any], fetched: str) -> str:
    """Return a clickable index of the paper page, project page, repository and resources.

    Args:
        record: The verified Hub paper record.
        fetched: When it arrived.

    Returns:
        The Markdown text.
    """
    base = str(record["id"])
    title = " ".join(str(record.get("title") or base).split())
    lines = [
        f"# Hugging Face: {title}",
        "",
        f"- Paper page: <https://huggingface.co/papers/{encoded(base)}>",
        f"- arXiv: <https://arxiv.org/abs/{base}>",
        *(
            f"- {label}: <{url}>"
            for field, label in PAGES
            if (url := weblink(record.get(field)))
        ),
        *(
            f"- Media: <{url}>"
            for url in map(weblink, record.get("mediaUrls") or [])
            if url
        ),
    ]
    for kind, (_, _, total, _) in KINDS.items():
        rows = linked(record, kind)
        lines += [
            "",
            f"## {kind.capitalize()}: {len(rows)} embedded of {record.get(total)}",
            "",
        ]
        lines += [f"- [{r['id']}](<{r['url']}>)" for r in rows]
        lines.append(f"- Complete list: `hf-{encoded(base)}-{kind}.json`")
    lines += ["", f"Source: Hugging Face `/api/papers/{base}`, fetched {fetched}."]
    return "\n".join(lines) + "\n"
