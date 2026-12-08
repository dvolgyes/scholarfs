"""The outcome of resolving the entries of one dropped file."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from scholarfs.bib.claim import Claim
from scholarfs.bib.judge import judge


@dataclass(frozen=True)
class Verdict:
    """The papers that the entries name, or why some name none.

    :ivar ids: Canonical S2 paper IDs, once each, in file order.
    :ivar problems: One line per entry without a single identity.
    :ivar records: The records that the batch lookup returned.
    """

    ids: tuple[str, ...] = ()
    problems: tuple[str, ...] = ()
    records: tuple[dict[str, Any], ...] = ()

    @classmethod
    def of(
        cls,
        claims: Sequence[Claim],
        found: Mapping[str, str | None],
        records: Sequence[dict[str, Any]],
    ) -> "Verdict":
        """Return the verdict on ``claims``, given what each reference names.

        Args:
            claims: One claim per entry, in file order.
            found: Each reference to its canonical S2 ID, or ``None``.
            records: The records that the lookup returned.

        Returns:
            The verdict.
        """
        ids: list[str] = []
        problems: list[str] = []
        for claim in claims:
            if problem := judge(claim, found):
                problems.append(f"{claim.key}: {problem}")
            else:
                ids.extend(t for r in claim.refs if (t := found[r]))
        return cls(tuple(dict.fromkeys(ids)), tuple(problems), tuple(records))
