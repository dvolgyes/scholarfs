"""The entries of a Hub paper directory."""

from functools import partial

from scholarfs.disk.dump import dump
from scholarfs.hf.encoded import encoded
from scholarfs.hf.kinds import KINDS
from scholarfs.hf.linkmd import linkmd
from scholarfs.hf.stats import stats
from scholarfs.hf.summary import summary
from scholarfs.nodes.blob import Blob
from scholarfs.nodes.folder import Child
from scholarfs.nodes.hfmeta import hfmeta
from scholarfs.nodes.hfpagetext import hfpagetext
from scholarfs.nodes.hfrecord import hfrecord
from scholarfs.nodes.hfresources import hfresources
from scholarfs.nodes.mount import Mount


def hfentries(mount: Mount, base: str) -> dict[str, Child]:
    """Return the files of the Hub paper of ``base``; empty when it no longer matches.

    The record files come from the cached record. The resource lists and
    the Markdown send their requests when opened.

    Args:
        mount: The mount.
        base: An arXiv ID without a version.

    Returns:
        The entries by name.
    """
    found = hfrecord(mount, base)
    if found.data["state"] != "matched":
        return {}
    record, key = found.data["paper"], f"hf-{encoded(base)}"
    text = summary(record)
    return {
        f"{key}-metadata.json": Blob(make=partial(hfmeta, mount, base)),
        f"{key}-links.md": Blob(linkmd(record, found.fetched).encode()),
        f"{key}-stats.json": Blob(dump(stats(record, found.fetched))),
        f"{key}-paper-page.md": Blob(make=partial(hfpagetext, mount, base)),
        **{
            f"{key}-{kind}.json": Blob(make=partial(hfresources, mount, base, kind))
            for kind in KINDS
        },
        **({f"{key}-ai-summary.md": Blob(text.encode())} if text else {}),
    }
