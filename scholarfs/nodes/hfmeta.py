"""The ``hf-<arxiv id>-metadata.json`` content."""

from scholarfs.disk.dump import dump
from scholarfs.nodes.hfrecord import hfrecord
from scholarfs.nodes.hubbed import hubbed
from scholarfs.nodes.mount import Mount
from scholarfs.pwc.saved import saved
from scholarfs.pwc.staleness import staleness

FIELDS = ("classification", "url_source", "edition")
CONTENT = (
    "the Hub Markdown is never the shared <id>-content.md: "
    "matching it to the selected edition is not implemented"
)


def hfmeta(mount: Mount, base: str) -> bytes:
    """Return the Hub record with its source and fetch time, and the class of the cached Markdown.

    Reading it never fetches the Markdown.

    Args:
        mount: The mount.
        base: An arXiv ID without a version.

    Returns:
        The JSON text.
    """
    found = hfrecord(mount, base)
    page = saved(hubbed(mount).paper(base) / "page.json")
    rendition = (
        {"classification": "not fetched"}
        if page is None
        else {k: page.data.get(k) for k in FIELDS} | {"fetched": page.fetched}
    )
    return dump(
        {
            "arxiv": base,
            "state": found.data["state"],
            "reason": found.data.get("reason"),
            "source": f"https://huggingface.co/api/papers/{base}",
            "fetched": found.fetched,
            "stale": staleness(found),
            "paper": found.data.get("paper"),
            "paper_page": rendition,
            "content": CONTENT,
        }
    )
