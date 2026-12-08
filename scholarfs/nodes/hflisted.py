"""The cached Hub paper directories."""

from functools import partial

from scholarfs.disk.isdir import isdir
from scholarfs.hf.decoded import decoded
from scholarfs.nodes.folder import Child, Folder
from scholarfs.nodes.hfentries import hfentries
from scholarfs.nodes.hfmatched import hfmatched
from scholarfs.nodes.hubbed import hubbed
from scholarfs.nodes.mount import Mount


def hflisted(mount: Mount) -> dict[str, Child]:
    """Return the Hub papers whose match this library caches; never sends a request."""
    papers = hubbed(mount).papers
    found = sorted(p.name for p in papers.iterdir()) if isdir(papers) else []
    return {
        name: Folder(partial(hfentries, mount, base))
        for name in found
        if (base := decoded(name)) and hfmatched(mount, base)
    }
