"""The seven paper feeds of a PwC taxonomy directory and their provider order."""

from types import MappingProxyType

FEEDS = MappingProxyType(
    {
        "trending-last_week": ("trending", 7),
        "trending-last_month": ("trending", 30),
        "trending-all_time": ("trending", None),
        "most_cited-last_week": ("citation_count", 7),
        "most_cited-last_month": ("citation_count", 30),
        "most_cited-all_time": ("citation_count", None),
        "newest": ("date_published", None),
    }
)
KINDS = MappingProxyType({"tasks": "task", "methods": "method"})
