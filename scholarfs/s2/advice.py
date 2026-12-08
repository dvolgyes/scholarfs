"""The answer of one recommendation run."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Advice:
    """The recommended papers and the inputs that S2 did not know.

    :ivar papers: The recommended records, best first.
    :ivar dropped: Input IDs that the run left out.
    """

    papers: list[dict[str, Any]]
    dropped: tuple[str, ...] = ()
