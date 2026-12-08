"""Where the PwC observations of a library live."""

from dataclasses import dataclass
from pathlib import Path

from scholarfs.pwc.patterns import PWC_ID


@dataclass(frozen=True)
class Places:
    """The paths under ``data/providers/paperswithcode.co/``.

    :ivar root: That directory.
    """

    root: Path

    @property
    def papers(self) -> Path:
        """The cached paper records, one directory each."""
        return self.root / "papers"

    @property
    def matches(self) -> Path:
        """The PwC-S2 match index."""
        return self.root / "matches.json"

    def paper(self, key: str) -> Path:
        """Return the cache directory of the PwC paper ``key``.

        Args:
            key: The PwC catalog ID.

        Returns:
            ``papers/<key>``.

        Raises:
            ValueError: When ``key`` is not a PwC catalog ID; provider data
                must not leave its directory.
        """
        if not PWC_ID.fullmatch(key):
            raise ValueError(f"not a PwC catalog ID: {key!r}")
        return self.papers / key
