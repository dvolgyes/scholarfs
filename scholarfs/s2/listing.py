"""Whether a kept S2 answer is a listing or the record of one paper or author."""

from urllib.parse import urlsplit

FAMILIES = frozenset({"search", "recommendations"})
LISTS = frozenset({"papers", "references", "citations"})


def listing(parts: object) -> bool:
    """Return whether the request that ``parts`` describe asks for a listing.

    Searches, title matches, snippet searches, recommendations, the papers
    of an author and the references or citations of a paper are listings;
    a paper, an author, a batch of records and a full text are not.
    """
    match parts:
        case [str(), str() as url, *_]:
            steps = [s for s in urlsplit(url).path.split("/") if s]
            last = steps[-1] if steps else ""
            return last in LISTS or not FAMILIES.isdisjoint(steps)
    return False
