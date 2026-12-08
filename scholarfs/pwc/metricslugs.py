"""The directory names of observed metrics."""

import hashlib
import re
from collections.abc import Iterable

UNSAFE = re.compile(r"[^a-z0-9]+")


def metricslugs(names: Iterable[str]) -> dict[str, str]:
    """Return each exact metric name under a slug; a slug collision takes a digest suffix."""
    found: dict[str, str] = {}
    for name in sorted(set(names)):
        slug = UNSAFE.sub("-", name.lower()).strip("-")[:80] or "metric"
        if slug in found:
            slug += "~" + hashlib.sha256(name.encode()).hexdigest()[:8]
        found[slug] = name
    return found
