"""The S2 papers that dropped entries name (D17)."""

from collections.abc import Callable, Sequence

from scholarfs.bib.answers import answers
from scholarfs.bib.claim import Claim
from scholarfs.bib.verdict import Verdict
from scholarfs.names.entry import S2_ID
from scholarfs.net.api import Api
from scholarfs.s2.papers import papers


def resolve(
    api: Api, claims: Sequence[Claim], canonical: Callable[[str], str]
) -> Verdict:
    """Resolve every claim to one canonical S2 paper ID.

    DOIs and arXiv IDs go to S2 in one batch lookup; S2 IDs resolve
    locally through the aliases. Every identifier of an entry must name
    the same paper. Titles are never matched.

    Args:
        api: The S2 client; a provider failure propagates as ``EIO``.
        claims: One claim per entry.
        canonical: Maps an S2 ID to its canonical ID.

    Returns:
        The IDs of the entries that resolve, and the problems of the rest.
    """
    refs = {r for c in claims for r in c.refs}
    remote = sorted(r for r in refs if not S2_ID.fullmatch(r))
    rows = papers(api, remote) if remote else []
    found: dict[str, str | None] = {r: canonical(r) for r in refs if S2_ID.fullmatch(r)}
    found |= answers(remote, rows, canonical)
    return Verdict.of(claims, found, [r for r in rows if r])
