"""The ``index.tsv`` of ``methods/``."""

from types import MappingProxyType

from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcfirst import pwcfirst
from scholarfs.pwc.saved import saved
from scholarfs.pwc.tsv import tsv

FILTERS = MappingProxyType(
    {"order_by": "paper_count", "order_direction": "desc", "page": 1, "limit": 25}
)
HEADER = ("slug", "name", "paper_count", "introduced_year", "source")


def pwcmethodindex(mount: Mount) -> bytes:
    """Return the resolved methods, then the first ``list_methods`` page by paper count.

    The first line states the coverage of that page.
    """
    found = pwcfirst(mount, "methods", "list_methods", dict(FILTERS))
    home = equipped(mount).places.root / "methods"
    records = (saved(p) for p in sorted(home.glob("*/record.json")))
    resolved = {
        m["slug"]: m | {"source": "resolved"}
        for r in records
        if r and isinstance(m := r.data.get("method"), dict) and "slug" in m
    }
    listed = [
        m | {"source": "list_methods"}
        for m in found.data.get("items") or []
        if m.get("slug") not in resolved
    ]
    coverage = "complete" if found.data.get("next_page") is None else "partial"
    note = f"# coverage: {coverage}; list_methods page 1 by paper count at {found.fetched}\n"
    return note.encode() + tsv(HEADER, [*resolved.values(), *listed])
