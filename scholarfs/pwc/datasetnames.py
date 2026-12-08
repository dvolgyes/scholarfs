"""The directory names of a task's datasets."""

from collections import Counter
from typing import Any

from scholarfs.pwc.patterns import PWC_ID, SLUG


def datasetnames(items: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Return each dataset under its slug, or ``<slug>~<id>`` when slugs collide.

    A row without a catalog ID is left out; one without a usable slug is
    named ``dataset~<id>``.
    """
    rows = {str(i.get("id")): i for i in items if PWC_ID.fullmatch(str(i.get("id")))}
    slugs = {
        k: s if SLUG.fullmatch(s := str(i.get("slug"))) else "dataset"
        for k, i in rows.items()
    }
    counts = Counter(slugs.values())
    return {
        slug if counts[slug] == 1 and slug != "dataset" else f"{slug}~{key}": rows[key]
        for key, slug in slugs.items()
    }
