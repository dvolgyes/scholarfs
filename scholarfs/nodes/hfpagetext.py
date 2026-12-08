"""The ``hf-<arxiv id>-paper-page.md`` content."""

from scholarfs.nodes.hfpage import hfpage
from scholarfs.nodes.mount import Mount


def hfpagetext(mount: Mount, base: str) -> bytes:
    """Return the Hub Markdown as the Hub sent it, or why there is none.

    Args:
        mount: The mount.
        base: An arXiv ID without a version.

    Returns:
        The text.
    """
    text = hfpage(mount, base).data["text"]
    return (
        text if text is not None else f"The Hub has no Markdown for arXiv {base}.\n"
    ).encode()
