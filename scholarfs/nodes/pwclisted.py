"""The cached PwC paper directories."""

from scholarfs.disk.exists import exists
from scholarfs.disk.isdir import isdir
from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.folder import Child
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcpaper import pwcpaper
from scholarfs.pwc.patterns import PWC_ID


def pwclisted(mount: Mount) -> dict[str, Child]:
    """Return the PwC papers whose record this library caches; never sends a request."""
    papers = equipped(mount).places.papers
    found = papers.iterdir() if isdir(papers) else []
    return {
        p.name: pwcpaper(mount, p.name)
        for p in found
        if PWC_ID.fullmatch(p.name) and exists(p / "record.json")
    }
