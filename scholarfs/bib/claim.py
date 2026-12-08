"""The identifiers that one dropped entry supplies."""

from dataclasses import dataclass

from scholarfs.bib.identities import identities
from scholarfs.bib.item import Item
from scholarfs.names.entry import S2_ID


@dataclass(frozen=True)
class Claim:
    """The paper that an entry names, as references to resolve.

    :ivar key: The citation key, for the log.
    :ivar refs: S2 IDs and ``DOI:`` or ``ARXIV:`` references.
    :ivar problem: Why the entry cannot name a paper, or ``None``.
    """

    key: str
    refs: frozenset[str] = frozenset()
    problem: str | None = None

    @classmethod
    def of(cls, item: Item) -> "Claim":
        """Return the claim of an entry.

        The identity comes from an S2 ID as citation key and from the
        identity fields. A malformed identity field is a problem; a
        citation key that is not an S2 ID is not.

        Args:
            item: The parsed entry.

        Returns:
            The claim.
        """
        found = identities(item.fields)
        refs = {ref for ref in found.values() if ref}
        if S2_ID.fullmatch(item.key.lower()):
            refs.add(item.key.lower())
        if bad := sorted(k for k, ref in found.items() if ref is None):
            return cls(item.key, frozenset(refs), f"malformed {', '.join(bad)}")
        return cls(item.key, frozenset(refs), None if refs else "no identifier")
