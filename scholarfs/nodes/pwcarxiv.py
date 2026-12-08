"""The PwC record of an arXiv ID, cached under its catalog ID."""

from typing import Any

from scholarfs.disk.dump import dump
from scholarfs.disk.replace import replace
from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.mount import Mount
from scholarfs.pwc.fetch import fetch
from scholarfs.pwc.patterns import PWC_ID
from scholarfs.stamp import stamp


def pwcarxiv(mount: Mount, base: str) -> dict[str, Any]:
    """Return the PwC answer for the arXiv ID ``base``; one request.

    An in-catalog record with a well-formed ID is saved as the cached
    record of that ID, so its directory opens without another request.
    """
    own = equipped(mount)
    found = fetch(own.pwc, base)
    key = str((found.get("paper") or {}).get("id"))
    if found.get("in_catalog") is True and PWC_ID.fullmatch(key):
        record = {"fetched": stamp(mount.store.clock()), "data": found}
        replace(own.places.paper(key) / "record.json", dump(record))
    return found
